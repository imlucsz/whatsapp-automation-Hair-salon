import os
from twilio.twiml.messaging_response import MessagingResponse
from datetime import datetime
import re
from BarbeariaDB import BarbeariaDB
from constants import PREÇOS_SERVICOS

class AdminManager:
    def __init__(self, sheet_render, admins=None, twilio_client=None):
       
        self.sheet_render = sheet_render
        self.admins = set(admins or [])
        self.admin_states = {}
        self.db = BarbeariaDB()
        self.twilio_client = twilio_client

        # Mesma tabela de preços usada no fluxo do cliente (constants.py),
        # pra evitar que os dois valores fiquem desatualizados um em relação ao outro
        self.precos_servicos = PREÇOS_SERVICOS
        


    def is_admin(self, number):
        return number in self.admins

    def is_banned(self, number):
        return self.db.usuario_banido(number)

    def ban_warning_message(self, number):
        # ...pode adaptar para usar avisos do banco se necessário...
        return None

    def process_message(self, number, text):
        """
        Processa a mensagem do admin e retorna resposta MessagingResponse.
        """
        res = MessagingResponse()
        state = self.admin_states.get(number, {"status": "main"})

        text = text.strip().lower()

        # Comando para sair e voltar ao menu principal
        if text == "0":
            self.admin_states[number] = {"status": "main"}
            return self.send_main_menu(res)

        status = state["status"]

        if status == "main":
            return self.handle_main_menu(number, text, res)
        elif status == "awaiting_manual_appointment":
            return self.handle_manual_appointment(number, text, res)
        elif status == "awaiting_cancel_appointment":
            return self.handle_cancel_appointment(number, text, res)
        elif status == "awaiting_ban_number":
            return self.handle_ban_number(number, text, res)
        elif status == "awaiting_unban_number":
            return self.handle_unban_number(number, text, res)

        else:
            # For unknown states, send main menu instead of error
            self.admin_states[number] = {"status": "main"}
            return self.send_main_menu(res)

    def send_main_menu(self, res):
        msg = (
           "🛠️ *Painel do Administrador - Barbearia Beleza Tropical* 🛠️\n\n"
        " 👋 *Escolha uma opção:*\n\n"
        "1️⃣  Exportar planilha para Google Sheets 🗂️\n"
        "2️⃣  Marcar horário manualmente 📝\n"
        "3️⃣  Desmarcar horário ❌\n"
        "4️⃣  Banir número 🚫\n"
        "5️⃣  Desbanir número ✅\n"
        "6️⃣  Gerar relatório mensal 📊\n"
        "7️⃣  Limpar agendamentos antigos (>2 meses) 🕒\n"
        "🔟  Limpar banco de dados (senha) 🔒\n"
        "0️⃣  Voltar ao menu principal ↩️\n\n"
        "Digite o número correspondente à ação desejada."

        )
        res.message(msg)
        return res

    def handle_main_menu(self, number, text, res):
        # For unrecognized commands, send main menu instead of error message
        if text == "1":
            # Enviar planilha gerada a partir do banco
            return self.sheet_render.serve_sheet(res)
        elif text == "2":
            self.admin_states[number] = {"status": "awaiting_manual_appointment"}
            res.message(
                "Digite os dados do agendamento manual no formato:\n"
                "Número;Nome;Serviço;Tipo de Corte;Dia (SEG, TER, QUI, SEX, SAB);Horário (HH:MM)\n\n"
                "Exemplo:\n"
                "5511999999999;João Silva;Corte de cabelo;Social;SEG;09:00\n\n"
                "Digite 0 para cancelar."
            )
            return res
        elif text == "3":
            self.admin_states[number] = {"status": "awaiting_cancel_appointment"}
            res.message(
                "Para desmarcar um horário, envie os dados no formato:\n"
                "Número;Dia (SEG, TER, QUI, SEX, SAB);Horário (HH:MM)\n\n"
                "Exemplo:\n"
                "5511999999999;SEG;09:00\n\n"
                "Digite 0 para cancelar."
            )
            return res
        elif text == "4":
            self.admin_states[number] = {"status": "awaiting_ban_number"}
            res.message("Digite o número que deseja banir (ex: 5511999999999) ou 0 para cancelar.")
            return res
        elif text == "5":
            self.admin_states[number] = {"status": "awaiting_unban_number"}
            res.message("Digite o número que deseja desbanir (ex: 5511999999999) ou 0 para cancelar.")
            return res
        elif text == "6":
            # Gerar relatório mensal diretamente
            report = self.generate_report()
            res.message(report)
            return res

        elif text == "7":
            # Limpar agendamentos antigos
            return self.handle_cleanup_old_appointments(res)
        elif text.startswith("10"):
            # Handle clear database with password
            parts = text.split()
            if len(parts) == 2:
                password = parts[1]
                return self.handle_clear_database(res, password)
            else:
                res.message("Formato inválido. Use: 10 senha")
                return res
        else:
            # Send main menu for unrecognized commands instead of error
            return self.send_main_menu(res)

    def handle_manual_appointment(self, number, text, res):
        if text == "0":
            self.admin_states[number] = {"status": "main"}
            return self.send_main_menu(res)

        parts = [p.strip() for p in text.split(";")]
        if len(parts) != 6:
            res.message("Formato inválido. Por favor, envie os dados no formato correto.")
            return res

        numero_cliente, nome, servico, tipo_corte, dia, horario = parts
        dia = dia.upper()
        if dia not in ["SEG", "TER", "QUI", "SEX", "SAB"]:
            res.message("Dia inválido. Use SEG, TER, QUI, SEX ou SAB.")
            return res

        # Obter valor do serviço
        valor_servico = self.precos_servicos.get(servico, 0.0)

        # Salvar no banco
        success = self.db.add_agendamento(
            numero=numero_cliente,
            nome=nome,
            servico=servico,
            tipo_corte=tipo_corte,
            horario=horario,
            dia_semana=dia,
            status="confirmado",
            valor=valor_servico
        )
        if success:
            res.message(f"✅ Agendamento manual adicionado para {nome} no dia {dia} às {horario}.")
            self.admin_states[number] = {"status": "main"}
            return self.send_main_menu(res)
        else:
            res.message("❌ Erro ao adicionar agendamento. Tente novamente.")
            return res

    def handle_cancel_appointment(self, number, text, res):
        if text == "0":
            self.admin_states[number] = {"status": "main"}
            return self.send_main_menu(res)

        parts = [p.strip() for p in text.split(";")]
        if len(parts) != 3:
            res.message("Formato inválido. Envie no formato: Número;Dia;Horário")
            return res

        numero_cliente, dia, horario = parts
        dia = dia.upper()
        if dia not in ["SEG", "TER", "QUI", "SEX", "SAB"]:
            res.message("Dia inválido. Use SEG, TER, QUI, SEX ou SAB.")
            return res

        # Remover do banco e invalidar cache
        success = self.sheet_render.remover_agendamento(
            numero=numero_cliente,
            horario=horario,
            dia_semana=dia
        )
        if success:
            res.message(f"✅ Agendamento do número {numero_cliente} no dia {dia} às {horario} foi cancelado.")
            # Send message to client if not banned
            if not self.is_banned(numero_cliente) and self.twilio_client:
                try:
                    self.twilio_client.messages.create(
                        from_=f"whatsapp:{os.getenv('TWILIO_WHATSAPP_NUMBER')}",
                        to=f"whatsapp:{numero_cliente}",
                        body=f"Seu agendamento para {dia} às {horario} foi cancelado pelo administrador."
                    )
                except Exception as e:
                    print(f"Erro ao enviar mensagem para {numero_cliente}: {e}")
        else:
            res.message(f"❌ Erro ao cancelar agendamento do número {numero_cliente}.")
        self.admin_states[number] = {"status": "main"}
        return self.send_main_menu(res)

    def handle_ban_number(self, number, text, res):
        if text == "0":
            self.admin_states[number] = {"status": "main"}
            return self.send_main_menu(res)

        numero_banir = text.strip()
        # Normalize number to start with + if missing
        if not numero_banir.startswith("+"):
            numero_banir = "+" + numero_banir
        if not re.match(r"^\+\d{10,15}$", numero_banir):
            res.message("Número inválido. Digite o número no formato internacional, só dígitos.")
            return res

        self.db.banir_usuario(numero_banir)
        res.message(f"🚫 Número {numero_banir} banido com sucesso.")
        self.admin_states[number] = {"status": "main"}
        return self.send_main_menu(res)

    def handle_unban_number(self, number, text, res):
        if text == "0":
            self.admin_states[number] = {"status": "main"}
            return self.send_main_menu(res)

        numero_desbanir = text.strip()
        # Normalize number to start with + if missing
        if not numero_desbanir.startswith("+"):
            numero_desbanir = "+" + numero_desbanir
        self.db.desbanir_usuario(numero_desbanir)
        res.message(f"✅ Número {numero_desbanir} desbanido com sucesso.")
        self.admin_states[number] = {"status": "main"}
        return self.send_main_menu(res)



    def generate_report(self):
        agendamentos = self.db.get_all_agendamentos()

        cortes_total = 0
        outros_total = 0
        receita_total = 0
        semanas = {}

        for ag in agendamentos:
            try:
                data = datetime.strptime(ag["data_agendamento"], "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue  # pula registros com data inválida

            # Cálculo automático das semanas baseado no dia da semana do primeiro dia do mês
            date_1st = datetime(data.year, data.month, 1)
            weekday_1st = date_1st.weekday()  # 0=Monday, 6=Sunday
            first_saturday = 1 + (5 - weekday_1st) % 7

            if data.day <= first_saturday:
                semana = 1
            else:
                semana = ((data.day - first_saturday - 1) // 7) + 2

            # Inicializar semana se não existir
            if semana not in semanas:
                semanas[semana] = {"cortes": 0, "outros": 0, "receita": 0}

            # Obter valor do serviço baseado no mapeamento de preços
            servico_nome = ag.get("servico", "").strip()
            valor = self.precos_servicos.get(servico_nome, 0.0)

            if "corte" in ag["servico"].lower():
                semanas[semana]["cortes"] += 1
                cortes_total += 1
            else:
                semanas[semana]["outros"] += 1
                outros_total += 1

            semanas[semana]["receita"] += valor
            receita_total += valor

        # Relatório mensal detalhado com semanas individuais
        relatorio = "📊 *Relatório Mensal Detalhado*\n\n"
        for s in sorted(semanas.keys()):
            dados = semanas[s]
            relatorio += (
                f"Semana {s}\n"
                f"✂️ {dados['cortes']} cortes de cabelo\n"
                f"🪒 {dados['outros']} outros serviços\n"
                f"💰 Receita: R$ {dados['receita']:.2f}\n\n"
            )
        relatorio += (
            "---------------------------------\n"
            f"📌 Total do mês:\n"
            f"✂️ {cortes_total} cortes de cabelo\n"
            f"🪒 {outros_total} outros serviços\n"
            f"💰 Receita total: R$ {receita_total:.2f}"
        )

        return relatorio



    def handle_cleanup_old_appointments(self, res):
        """Limpa agendamentos antigos (>3 meses)"""
        try:
            success = self.db.delete_agendamentos_older_than_3_months()
            if success:
                res.message("✅ Agendamentos antigos (>3 meses) foram limpos com sucesso.")
            else:
                res.message("❌ Erro ao limpar agendamentos antigos.")
            return res
        except Exception as e:
            res.message(f"❌ Erro ao limpar agendamentos: {str(e)}")
            return res

    def handle_clear_database(self, res, password):
        """Limpa todas as tabelas do banco de dados se a senha estiver correta"""
        correct_password = os.getenv("ADMIN_CLEAR_DB_PASSWORD")

        if not correct_password:
            res.message("❌ Configuração de segurança ausente. Defina ADMIN_CLEAR_DB_PASSWORD no arquivo .env.")
            return res

        if password == correct_password:
            try:
                self.db.clear_all_tables()
                res.message("✅ Banco de dados limpo com sucesso.")
            except Exception as e:
                res.message(f"❌ Erro ao limpar banco de dados: {str(e)}")
        else:
            res.message("❌ Senha incorreta. Acesso negado.")
        return res
