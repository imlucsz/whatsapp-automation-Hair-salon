from BarbeariaDB import BarbeariaDB
from datetime import datetime, timedelta
import pytz
import random

class OtimizadorCustos:
    def __init__(self, db):
        self.db = db
        self.tz = pytz.timezone("America/Sao_Paulo")

    def enviar_lembrete_janela(self, numero=None):
        """Envia mensagem educativa para clientes inativos reiniciando janela"""
        if numero:
            clientes = [numero]
        else:
            clientes = self.db.get_clientes_fora_janela()

        mensagens_enviadas = 0
        for numero in clientes:
            # Verifica se é horário comercial (evita spam noturno)
            agora = datetime.now(self.tz)
            if agora.hour < 8 or agora.hour > 20:
                continue

            # Mensagem educativa personalizada baseada no histórico
            mensagem = self._gerar_mensagem_personalizada(numero)

            # AQUI VOCÊ IMPLEMENTA O ENVIO DA MENSAGEM
            # sucesso = enviar_mensagem(numero, mensagem)
            sucesso = True  # Simulando sucesso para teste

            if sucesso:
                # Reinicia a janela de 24h
                self.db.registrar_interacao(numero)
                print(f"Lembrete enviado para {numero}")
                mensagens_enviadas += 1

        return mensagens_enviadas

    def _gerar_mensagem_personalizada(self, numero):
        """Gera mensagem personalizada baseada no histórico do cliente"""
        user = self.db.users.find_one({'numero': numero})
        if not user:
            return self._mensagem_padrao()

        # Verifica histórico de serviços
        agendamentos = list(self.db.agendamentos.find({'numero': numero}))
        servicos_frequentes = {}
        for ag in agendamentos:
            servico = ag.get('servico', '')
            servicos_frequentes[servico] = servicos_frequentes.get(servico, 0) + 1

        if servicos_frequentes:
            servico_mais_frequente = max(servicos_frequentes, key=servicos_frequentes.get)
        else:
            servico_mais_frequente = "corte de cabelo"

        mensagens = {
            "Corte de cabelo": [
                "💇‍♂️ *Dica da Barbearia*: Mantenha o cabelo sempre hidratado! Quer agendar um corte?",
                "✂️ *Barbearia Beleza Tropical*: Seu cabelo está crescendo? Venha cuidar dele!",
                "💈 *Lembrete*: Já faz tempo que você não corta o cabelo. Agende seu horário!"
            ],
            "Pezinho": [
                "🪒 *Acabamento em dia faz toda diferença!* Que tal alinhar o pezinho e deixar o corte impecável?",
                 "💈 *Barbearia Beleza Tropical*: O pezinho é o toque final do visual! Venha deixar o corte na régua.",
                "✂️ *Lembrete de estilo*: Um bom pezinho mantém o corte sempre alinhado. Agende sua visita!",
                "🔥 *Detalhe que faz o visual*: Mantenha o pezinho feito e fique sempre apresentável.",
                "✨ *Dica de cuidado*: O pezinho bem feito valoriza o corte e o rosto. Que tal agendar agora?"
],

            "Sobrancelha": [
                "👁️ *Sobrancelhas perfeitas*: Defina seu olhar! Agende sua sobrancelha.",
                "✨ *Barbearia Beleza Tropical*: Sobrancelhas bem feitas fazem toda diferença!",
                "💫 *Lembrete*: Sobrancelhas precisam de manutenção regular. Venha cuidar!"
            ],
            "Luzes": [
                "🌟 *Ilumine seu visual*: Luzes para um cabelo incrível! Agende seu horário.",
                "💇‍♂️ *Barbearia Beleza Tropical*: Transforme seu visual com luzes!",
                "✨ *Dica*: Luzes dão vida ao cabelo. Venha renovar seu look!"
            ],
            "Relaxamento": [
                "💆‍♂️ *Cabelos lisos e saudáveis*: Relaxamento profissional! Agende agora.",
                "✨ *Barbearia Beleza Tropical*: Cabelos disciplinados e brilhantes!",
                "💫 *Lembrete*: Relaxamento mantém seus cabelos sempre perfeitos."
            ]
        }

        if servico_mais_frequente in mensagens:
            return random.choice(mensagens[servico_mais_frequente])
        else:
            return self._mensagem_padrao()

    def _mensagem_padrao(self):
        """Mensagem padrão para clientes sem histórico"""
        mensagens = [
            "💈 *Barbearia Beleza Tropical*: Sentimos sua falta! Venha cuidar da sua aparência.",
            "✂️ *Dica*: Manter os cuidados regulares deixa você sempre bem apresentável!",
            "👋 *Oi!* Já faz tempo que você não nos visita. Que tal agendar um horário?",
            "💇‍♂️ *Lembrete*: Cabelos e barba bem cuidados elevam sua confiança!",
            "✨ *Barbearia Beleza Tropical*: Seu visual merece atenção. Venha nos visitar!"
        ]
        return random.choice(mensagens)

    def calcular_economia_mensal(self):
        """Calcula economia mensal baseada nos lembretes enviados"""
        custos = self.db.calcular_custos_mensais()
        economia = self.db.estimar_economia()

        return {
            'custos_atuais': custos,
            'economia_estimada': economia,
            'relatorio_janela': self.db.relatorio_janela()
        }

    def enviar_relatorio_diario(self):
        """Envia relatório diário de custos e economia para admins"""
        relatorio = self.calcular_economia_mensal()

        mensagem = "📊 *RELATÓRIO DIÁRIO - OTIMIZAÇÃO DE CUSTOS*\n\n"
        mensagem += f"💰 *Custos do mês atual:*\n"
        mensagem += f"• Total: R$ {relatorio['custos_atuais']['total_custos']:.2f}\n"
        mensagem += f"• Mensagens: {relatorio['custos_atuais']['total_mensagens']}\n"
        mensagem += f"• Custo médio: R$ {relatorio['custos_atuais']['custo_medio']:.4f}\n\n"

        mensagem += f"💸 *Economia estimada:*\n"
        mensagem += f"• Mensal: R$ {relatorio['economia_estimada']['economia_mensal']:.2f}\n"
        mensagem += f"• Percentual: {relatorio['economia_estimada']['percentual_economia']:.1f}%\n\n"

        mensagem += f"📈 *Uso da janela 24h:*\n"
        janela = relatorio['relatorio_janela']
        mensagem += f"• Dentro da janela: {janela['clientes_dentro_janela']} ({janela['percentual_dentro']:.1f}%)\n"
        mensagem += f"• Fora da janela: {janela['clientes_fora_janela']} ({janela['percentual_fora']:.1f}%)\n"
        mensagem += f"• Recomendação: {janela['recomendacao']}\n\n"

        mensagem += "🤖 *Otimizador de Custos - Barbearia Beleza Tropical*"

        # AQUI IMPLEMENTAR ENVIO PARA ADMINS
        # for admin in admins:
        #     enviar_mensagem(admin, mensagem)

        print("Relatório diário enviado para admins")
        return mensagem



    def analisar_padroes_interacao(self):
        """Analisa padrões de interação para otimização"""
        # Busca interações dos últimos 30 dias
        limite = datetime.now(self.tz) - timedelta(days=30)
        pipeline = [
            {
                '$match': {
                    'historico_interacoes': {'$exists': True}
                }
            },
            {
                '$unwind': '$historico_interacoes'
            },
            {
                '$match': {
                    'historico_interacoes.data': {'$gte': limite}
                }
            },
            {
                '$group': {
                    '_id': {
                        'hora': {'$hour': '$historico_interacoes.data'},
                        'dia_semana': {'$dayOfWeek': '$historico_interacoes.data'}
                    },
                    'total': {'$sum': 1}
                }
            },
            {
                '$sort': {'total': -1}
            }
        ]

        resultados = list(self.db.users.aggregate(pipeline))

        if resultados:
            melhor_hora = resultados[0]['_id']['hora']
            melhor_dia = resultados[0]['_id']['dia_semana']

            return {
                'melhor_hora_envio': melhor_hora,
                'melhor_dia_envio': melhor_dia,
                'total_interacoes': sum(r['total'] for r in resultados)
            }
        return None

    def otimizar_horarios_envio(self):
        """Otimiza horários de envio baseado em padrões de interação"""
        padroes = self.analisar_padroes_interacao()

        if padroes:
            recomendacao = f"📊 *OTIMIZAÇÃO DE HORÁRIOS*\n\n"
            recomendacao += f"Melhor horário para lembretes: {padroes['melhor_hora_envio']:02d}:00\n"
            recomendacao += f"Melhor dia da semana: {self._dia_semana_nome(padroes['melhor_dia_envio'])}\n"
            recomendacao += f"Total de interações analisadas: {padroes['total_interacoes']}\n\n"
            recomendacao += "💡 *Dica*: Envie lembretes nestes horários para maior engajamento!"

            return recomendacao
        return "Não há dados suficientes para otimização de horários."

    def _dia_semana_nome(self, dia_numero):
        """Converte número do dia da semana para nome"""
        dias = {
            1: "Domingo",
            2: "Segunda",
            3: "Terça",
            4: "Quarta",
            5: "Quinta",
            6: "Sexta",
            7: "Sábado"
        }
        return dias.get(dia_numero, "Desconhecido")

    def dashboard_custos(self):
        """Gera dashboard completo de custos e otimizações"""
        custos = self.calcular_economia_mensal()
        padroes = self.analisar_padroes_interacao()

        dashboard = "📊 *DASHBOARD DE CUSTOS - BARBEARIA BELEZA TROPICAL*\n\n"

        # Custos atuais
        dashboard += "💰 *CUSTOS ATUAIS*\n"
        dashboard += f"• Total mensal: R$ {custos['custos_atuais']['total_custos']:.2f}\n"
        dashboard += f"• Mensagens enviadas: {custos['custos_atuais']['total_mensagens']}\n"
        dashboard += f"• Custo médio: R$ {custos['custos_atuais']['custo_medio']:.4f}\n\n"

        # Economia
        dashboard += "💸 *ECONOMIA ESTIMADA*\n"
        dashboard += f"• Economia mensal: R$ {custos['economia_estimada']['economia_mensal']:.2f}\n"
        dashboard += f"• Percentual: {custos['economia_estimada']['percentual_economia']:.1f}%\n\n"

        # Janela 24h
        janela = custos['relatorio_janela']
        dashboard += "⏰ *JANELA DE 24H*\n"
        dashboard += f"• Dentro: {janela['clientes_dentro_janela']} ({janela['percentual_dentro']:.1f}%)\n"
        dashboard += f"• Fora: {janela['clientes_fora_janela']} ({janela['percentual_fora']:.1f}%)\n"
        dashboard += f"• Status: {janela['recomendacao']}\n\n"

        # Padrões de interação
        if padroes:
            dashboard += "📈 *PADRÕES DE INTERAÇÃO*\n"
            dashboard += f"• Melhor horário: {padroes['melhor_hora_envio']:02d}:00\n"
            dashboard += f"• Melhor dia: {self._dia_semana_nome(padroes['melhor_dia_envio'])}\n\n"

        dashboard += "🤖 *Sistema de Otimização Automática Ativo*"

        return dashboard
