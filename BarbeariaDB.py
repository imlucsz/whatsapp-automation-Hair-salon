import os
from pymongo import MongoClient
from datetime import datetime, timedelta
import pytz
from dotenv import load_dotenv
import importlib

load_dotenv(override=True)
importlib.invalidate_caches()

SAO_PAULO_TZ = pytz.timezone("America/Sao_Paulo")

class BarbeariaDB:
    def __init__(self, uri=None):
        if uri is None:
            uri = os.getenv('MONGODB_URI') or os.getenv('MONGO_URI')
        self.client = MongoClient(uri)
        self.db = self.client['barbearia']
        self.users = self.db['users']
        self.agendamentos = self.db['agendamentos']
        self.banidos = self.db['banidos']

        # Create indexes for performance optimization
        self.agendamentos.create_index([("numero", 1)])
        self.agendamentos.create_index([("data", 1)])
        self.agendamentos.create_index([("dia_semana", 1)])
        self.agendamentos.create_index([("horario", 1)])

        # Timezone for Sao Paulo
        self.tz = SAO_PAULO_TZ

    def salvar_agendamento(self, numero, servico, data, nome, tipo_corte="", dia_semana="", status="confirmado", valor=None):
        agendamento_data = {
            'numero': numero,
            'servico': servico,
            'data': data,
            'nome': nome,
            'tipo_corte': tipo_corte,
            'dia_semana': dia_semana,
            'status': status,
            'data_agendamento': datetime.now(self.tz).strftime("%Y-%m-%d %H:%M:%S")
        }

        # Adicionar valor apenas se fornecido
        if valor is not None:
            agendamento_data['valor'] = valor

        self.agendamentos.insert_one(agendamento_data)

    def buscar_agendamentos_semana(self):
        hoje = datetime.now(self.tz)
        inicio_semana = hoje - timedelta(days=hoje.weekday())
        fim_semana = inicio_semana + timedelta(days=6)
        return list(self.agendamentos.find({
            'data': {'$gte': inicio_semana, '$lte': fim_semana}
        }))

    def banir_usuario(self, numero):
        self.banidos.update_one({'numero': numero}, {'$set': {'banido': True}}, upsert=True)

    def desbanir_usuario(self, numero):
        self.banidos.delete_one({'numero': numero})

    def usuario_banido(self, numero):
        ban = self.banidos.find_one({'numero': numero})
        return ban and ban.get('banido', False)

    def _serialize_state(self, state):
        """Serialize datetime objects in state"""
        if not isinstance(state, dict):
            return state
        serialized = {}
        for key, value in state.items():
            if key == 'messages' and isinstance(value, list):
                serialized[key] = []
                for msg in value:
                    if isinstance(msg, dict) and 'date' in msg and isinstance(msg['date'], datetime):
                        msg_copy = msg.copy()
                        msg_copy['date'] = msg['date'].isoformat()
                        serialized[key].append(msg_copy)
                    else:
                        serialized[key].append(msg)
            else:
                serialized[key] = value
        return serialized

    def _deserialize_state(self, state):
        """Deserialize datetime objects in state"""
        if not isinstance(state, dict):
            return state
        deserialized = {}
        for key, value in state.items():
            if key == 'messages' and isinstance(value, list):
                deserialized[key] = []
                for msg in value:
                    if isinstance(msg, dict) and 'date' in msg and isinstance(msg['date'], str):
                        msg_copy = msg.copy()
                        try:
                            dt = datetime.fromisoformat(msg['date'])
                            # Properly localize naive datetime to Sao Paulo timezone
                            if dt.tzinfo is None:
                                msg_copy['date'] = self.tz.localize(dt)
                            else:
                                msg_copy['date'] = dt
                        except ValueError:
                            # If parsing fails, keep as string
                            pass
                        deserialized[key].append(msg_copy)
                    else:
                        deserialized[key].append(msg)
            else:
                deserialized[key] = value
        return deserialized

    def get_agendamentos_por_numero(self, numero):
        """Retorna todos os agendamentos de um cliente específico"""
        try:
            agendamentos = self.agendamentos.find({'numero': numero, 'status': 'confirmado'})
            return list(agendamentos)
        except Exception as e:
            print(f"Erro ao buscar agendamentos do cliente {numero}: {e}")
            return []

    def pode_cancelar_agendamento(self, dia_semana, horario):
        """Verifica se o agendamento pode ser cancelado (pelo menos 1 hora de antecedência)"""
        try:
            # Mapear dia da semana para data real
            dias_map = {"SEG": 0, "TER": 1, "QUI": 3, "SEX": 4, "SAB": 5}
            hoje = datetime.now(self.tz)
            dia_numero = dias_map.get(dia_semana.upper())

            if dia_numero is None:
                return False

            # Calcular data do agendamento
            dias_para_adicionar = (dia_numero - hoje.weekday() + 7) % 7
            if dias_para_adicionar == 0 and hoje.hour >= int(horario.split(':')[0]):
                dias_para_adicionar = 7

            data_agendamento = hoje + timedelta(days=dias_para_adicionar)
            data_agendamento = data_agendamento.replace(
                hour=int(horario.split(':')[0]),
                minute=int(horario.split(':')[1]),
                second=0,
                microsecond=0
            )

            # Verificar se faltam pelo menos 1 hora
            diferenca = (data_agendamento - hoje).total_seconds()
            return diferenca >= 3600  # 1 hora em segundos

        except Exception as e:
            print(f"Erro ao verificar possibilidade de cancelamento: {e}")
            return False

    def get_all_agendamentos(self):
        """Retorna todos os agendamentos"""
        return list(self.agendamentos.find({}))

    def add_agendamento(self, numero, nome, servico, tipo_corte, horario, dia_semana, status="confirmado", valor=None):
        """Adiciona um novo agendamento"""
        try:
            agendamento_data = {
                'numero': numero,
                'nome': nome,
                'servico': servico,
                'tipo_corte': tipo_corte,
                'horario': horario,
                'dia_semana': dia_semana,
                'status': status,
                'data_agendamento': datetime.now(self.tz).strftime("%Y-%m-%d %H:%M:%S")
            }

            # Adicionar valor apenas se fornecido
            if valor is not None:
                agendamento_data['valor'] = valor

            self.agendamentos.insert_one(agendamento_data)
            return True
        except Exception as e:
            print(f"Erro ao adicionar agendamento: {e}")
            return False

    def remover_agendamento(self, numero, dia, horario):
        """Remove um agendamento específico"""
        try:
            self.agendamentos.delete_one({
                'numero': numero,
                'dia_semana': dia,
                'horario': horario
            })
            return True
        except Exception as e:
            print(f"Erro ao remover agendamento: {e}")
            return False

    def desmarcar_agendamento(self, numero, dia, horario):
        """Alias para remover_agendamento (compatibilidade com SheetRender)"""
        return self.remover_agendamento(numero, dia, horario)

    def get_banned_users(self):
        """Retorna lista de usuários banidos"""
        return list(self.banidos.find({'banido': True}))

    def save_user_state(self, numero, state):
        """Salva o estado do usuário no banco"""
        try:
            serialized_state = self._serialize_state(state)
            self.users.update_one(
                {'numero': numero},
                {'$set': {'state': serialized_state, 'last_updated': datetime.now(self.tz)}},
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Erro ao salvar estado do usuário: {e}")
            return False

    def save_user_profile(self, numero, profile_name):
        """Salva o nome do perfil do usuário no banco"""
        try:
            self.users.update_one(
                {'numero': numero},
                {'$set': {'profile_name': profile_name, 'last_updated': datetime.now(self.tz)}},
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Erro ao salvar perfil do usuário: {e}")
            return False

    def get_user_state(self, numero):
        """Obtém o estado do usuário do banco"""
        try:
            user = self.users.find_one({'numero': numero})
            if user and 'state' in user:
                return self._deserialize_state(user['state'])
            return None
        except Exception as e:
            print(f"Erro ao obter estado do usuário: {e}")
            return None

    def delete_user_state(self, numero):
        """Remove o estado do usuário do banco"""
        try:
            self.users.delete_one({'numero': numero})
            return True
        except Exception as e:
            print(f"Erro ao deletar estado do usuário: {e}")
            return False

    def reset_user_state(self, numero):
        """Reseta a sessão do usuário para o estado inicial / sem estado."""
        try:
            self.users.delete_one({'numero': numero})
            return True
        except Exception as e:
            print(f"Erro ao resetar estado do usuário: {e}")
            return False

    def remover_agendamentos_por_numero(self, numero):
        """Remove todos os agendamentos de um usuário específico"""
        try:
            result = self.agendamentos.delete_many({'numero': numero})
            if result.deleted_count > 0:
                print(f"Removidos {result.deleted_count} agendamentos do usuário {numero}")
            return True
        except Exception as e:
            print(f"Erro ao remover agendamentos do usuário {numero}: {e}")
            return False

    def get_banido_avisos(self, numero):
        """Obtém o número de avisos de um usuário banido"""
        try:
            ban = self.banidos.find_one({'numero': numero})
            if ban:
                return ban.get('avisos', 0)
            return 0
        except Exception as e:
            print(f"Erro ao obter avisos do usuário banido {numero}: {e}")
            return 0

    def increment_banido_avisos(self, numero):
        """Incrementa o contador de avisos de um usuário banido"""
        try:
            self.banidos.update_one(
                {'numero': numero},
                {'$inc': {'avisos': 1}},
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Erro ao incrementar avisos do usuário banido {numero}: {e}")
            return False

    def delete_agendamentos_older_than_3_months(self):
        """Remove agendamentos com mais de 2 meses, preservando a semana atual"""
        try:
            hoje = datetime.now(self.tz)
            limite = hoje - timedelta(days=60)  # 3 meses
            limite_str = limite.strftime("%Y-%m-%d %H:%M:%S")

            # Remove agendamentos com data_agendamento < limite
            # Como a semana atual é futura, não há conflito
            result = self.agendamentos.delete_many({
                'data_agendamento': {'$lt': limite_str}
            })
            print(f"Removidos {result.deleted_count} agendamentos antigos.")
            return True
        except Exception as e:
            print(f"Erro ao deletar agendamentos antigos: {e}")
            return False

    def clear_all_tables(self):
        """Limpa todas as tabelas (coleções) do banco de dados"""
        try:
            self.agendamentos.drop()
            self.users.drop()
            self.banidos.drop()
            print("Todas as coleções foram limpas.")
            return True
        except Exception as e:
            print(f"Erro ao limpar todas as coleções: {e}")
            return False

    # ============ OTIMIZAÇÃO DE CUSTOS - CONTROLE DA JANELA DE 24H ============

    def registrar_interacao(self, numero):
        """Registra toda interação do cliente para controle de janela de 24h"""
        try:
            agora = datetime.now(self.tz)
            self.users.update_one(
                {'numero': numero},
                {
                    '$set': {
                        'ultima_interacao': agora
                    },
                    '$inc': {
                        'total_interacoes': 1
                    },
                    '$push': {
                        'historico_interacoes': {
                            'data': agora,
                            'tipo': 'mensagem_recebida'
                        }
                    }
                },
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Erro ao registrar interação: {e}")
            return False

    def dentro_janela_24h(self, numero):
        """Verifica se está dentro da janela de 24h após última mensagem"""
        try:
            user = self.users.find_one({'numero': numero})
            if not user or 'ultima_interacao' not in user:
                return False

            ultima_interacao = user['ultima_interacao']
            # Garantir que a data está no timezone correto
            if ultima_interacao.tzinfo is None:
                ultima_interacao = self.tz.localize(ultima_interacao)

            tempo_decorrido = (datetime.now(self.tz) - ultima_interacao).total_seconds()
            return tempo_decorrido < 86400  # 24 horas em segundos
        except Exception as e:
            print(f"Erro ao verificar janela: {e}")
            return False

    def get_clientes_fora_janela(self):
        """Retorna lista de clientes fora da janela de 24h"""
        try:
            limite_tempo = datetime.now(self.tz) - timedelta(seconds=86400)
            clientes = self.users.find({
                '$or': [
                    {'ultima_interacao': {'$lt': limite_tempo}},
                    {'ultima_interacao': {'$exists': False}}
                ]
            })
            return [cliente['numero'] for cliente in clientes]
        except Exception as e:
            print(f"Erro ao buscar clientes fora da janela: {e}")
            return []

    def registrar_custo_mensagem(self, numero, custo, tipo_mensagem):
        """Registra custo de mensagem enviada para analytics"""
        try:
            agora = datetime.now(self.tz)
            self.users.update_one(
                {'numero': numero},
                {
                    '$inc': {
                        'custos_mensais': custo,
                        'total_mensagens_enviadas': 1
                    },
                    '$push': {
                        'historico_custos': {
                            'data': agora,
                            'custo': custo,
                            'tipo': tipo_mensagem
                        }
                    }
                },
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Erro ao registrar custo: {e}")
            return False

    def calcular_custos_mensais(self):
        """Calcula custos totais do mês atual"""
        try:
            inicio_mes = datetime.now(self.tz).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            pipeline = [
                {
                    '$match': {
                        'historico_custos': {'$exists': True}
                    }
                },
                {
                    '$unwind': '$historico_custos'
                },
                {
                    '$match': {
                        'historico_custos.data': {'$gte': inicio_mes}
                    }
                },
                {
                    '$group': {
                        '_id': None,
                        'total_custos': {'$sum': '$historico_custos.custo'},
                        'total_mensagens': {'$sum': 1}
                    }
                }
            ]
            result = list(self.users.aggregate(pipeline))
            if result:
                return {
                    'total_custos': result[0]['total_custos'],
                    'total_mensagens': result[0]['total_mensagens'],
                    'custo_medio': result[0]['total_custos'] / result[0]['total_mensagens']
                }
            return {'total_custos': 0, 'total_mensagens': 0, 'custo_medio': 0}
        except Exception as e:
            print(f"Erro ao calcular custos mensais: {e}")
            return {'total_custos': 0, 'total_mensagens': 0, 'custo_medio': 0}

    def estimar_economia(self):
        """Estima economia potencial baseada no uso da janela"""
        try:
            custos_atuais = self.calcular_custos_mensais()
            total_mensagens = custos_atuais['total_mensagens']

            # Assumindo que mensagens fora da janela custam 0.0118 e dentro 0.005
            # Estimativa: 30% das mensagens estão fora da janela atualmente
            mensagens_fora = int(total_mensagens * 0.3)
            mensagens_dentro = total_mensagens - mensagens_fora

            custo_atual = (mensagens_dentro * 0.005) + (mensagens_fora * 0.0118)
            custo_otimizado = total_mensagens * 0.005  # Todas dentro da janela
            economia = custo_atual - custo_otimizado

            return {
                'custo_atual_estimado': custo_atual,
                'custo_otimizado': custo_otimizado,
                'economia_mensal': economia,
                'percentual_economia': (economia / custo_atual * 100) if custo_atual > 0 else 0
            }
        except Exception as e:
            print(f"Erro ao estimar economia: {e}")
            return {'economia_mensal': 0, 'percentual_economia': 0}

    def relatorio_janela(self):
        """Gera relatório detalhado sobre uso da janela de 24h"""
        try:
            total_clientes = self.users.count_documents({})
            clientes_fora = len(self.get_clientes_fora_janela())
            clientes_dentro = total_clientes - clientes_fora

            percentual_dentro = (clientes_dentro / total_clientes * 100) if total_clientes > 0 else 0
            percentual_fora = (clientes_fora / total_clientes * 100) if total_clientes > 0 else 0

            return {
                'total_clientes': total_clientes,
                'clientes_dentro_janela': clientes_dentro,
                'clientes_fora_janela': clientes_fora,
                'percentual_dentro': percentual_dentro,
                'percentual_fora': percentual_fora,
                'recomendacao': 'Excelente' if percentual_dentro > 80 else 'Bom' if percentual_dentro > 60 else 'Precisa melhorar'
            }
        except Exception as e:
            print(f"Erro ao gerar relatório: {e}")
            return {'total_clientes': 0, 'clientes_dentro_janela': 0, 'clientes_fora_janela': 0}

    def get_clientes_inativos(self, dias=7):
        """Retorna clientes inativos há mais de X dias"""
        try:
            limite_tempo = datetime.now(self.tz) - timedelta(days=dias)
            clientes = self.users.find({
                '$or': [
                    {'ultima_interacao': {'$lt': limite_tempo}},
                    {'ultima_interacao': {'$exists': False}}
                ]
            })
            return [cliente['numero'] for cliente in clientes]
        except Exception as e:
            print(f"Erro ao buscar clientes inativos: {e}")
            return []
