"""
Gerenciador do fluxo de usuário da Barbearia Beleza Tropical
"""
from constants import *
from messages import MessageManager
from sheetrender import SheetRender
from twilio.twiml.messaging_response import MessagingResponse
import re

class UserFlowManager:
    """Classe responsável por gerenciar o fluxo de estados do usuário"""

    def __init__(self, db, sheet_render):
        self.db = db
        self.sheet_render = sheet_render
        self.message_manager = MessageManager()

    def handle_main_menu(self, res, user_state, option, profile_name):
        """Handler do menu principal"""
        if option == 1:
            user_state["status"] = "choose-service"
            return self.send_services_menu(res)
        elif option == 2:
            return self.handle_cancelar_agendamento_init(res, user_state)
        elif option == 3:
            user_state["status"] = "finalized"
            res.message(self.message_manager.get_finalized_message())
            return res
        else:
            res.message(self.message_manager.get_invalid_option_message())
            return res

    def handle_service_choice(self, res, user_state, text):
        """Handler da escolha de serviço"""
        if text in SERVICOS:
            servico = SERVICOS[text]
            user_state["choosen_service"] = servico
            if servico == "Corte de cabelo":
                user_state["status"] = "choose-cut"
                return self.send_cut_options(res)
            else:
                user_state["status"] = "aguardando_dia"
                res.message(self.message_manager.get_day_selection_message())
                return res
        else:
            res.message(self.message_manager.get_invalid_service_message())
            return res

    def handle_cut_choice(self, res, user_state, text):
        """Handler da escolha de tipo de corte"""
        if text in TIPOS_CORTE:
            user_state["choosen_cut"] = TIPOS_CORTE[text]
            user_state["status"] = "aguardando_dia"
            res.message(self.message_manager.get_day_selection_message())
            return res
        elif text == "4":
            user_state["status"] = "custom_cut"
            res.message("Digite o nome do corte desejado:")
            return res
        else:
            res.message("Opção inválida. Escolha 1-4.")
            return res

    def handle_dia_escolhido(self, res, user_state, text):
        """Handler da escolha de dia"""
        agora = datetime.now(SAO_PAULO_TZ)
        hoje_weekday = agora.weekday()

        dias_map = {"1": "segunda", "2": "terça", "3": "quinta", "4": "sexta", "5": "sábado"}
        dias_weekday = {"segunda": 0, "terça": 1, "quinta": 3, "sexta": 4, "sábado": 5}

        if text in dias_map:
            dia = dias_map[text]
            if dias_weekday[dia] >= hoje_weekday:
                user_state["dia_escolhido"] = dia
                user_state["status"] = "aguardando_horario"
                return self.mostrar_horarios_disponiveis(res, user_state["number"], dia)
            else:
                res.message("Este dia já passou. Escolha um dia futuro.")
                return res
        else:
            res.message(self.message_manager.get_invalid_day_message())
            return res

    def mostrar_horarios_disponiveis(self, res, number, dia_escolhido):
        """Mostra horários disponíveis"""
        horarios_ocupados = self.sheet_render.get_horarios_ocupados(DAY_SHEET[dia_escolhido])
        agora = datetime.now(SAO_PAULO_TZ)
        hoje_nome = WEEKDAY_TO_DIA[agora.weekday()]

        horarios_formatados = []
        for h in HORARIOS:
            if h in PAUSAS:
                continue

            if dia_escolhido == hoje_nome:
                hora, minuto = map(int, h.split(":"))
                # Verificar se está dentro da antecedência mínima de 30 minutos
                agora_mais_30 = agora + timedelta(minutes=30)
                if (hora < agora_mais_30.hour) or (hora == agora_mais_30.hour and minuto <= agora_mais_30.minute):
                    horarios_formatados.append(f"{h} ❌ (muito próximo)")
                    continue

            if h in horarios_ocupados:
                horarios_formatados.append(f"{h} ❌ (ocupado)")
            else:
                horarios_formatados.append(f"{h} ✅")

        res.message(self.message_manager.get_horarios_message(horarios_formatados))
        return res

    def handle_horario_escolhido(self, res, user_state, text):
        """Handler da escolha de horário"""
        dia_escolhido = user_state.get("dia_escolhido")
        if not dia_escolhido:
            res.message("Ops! Não encontrei o dia escolhido. Voltando ao menu principal.")
            user_state["status"] = "main"
            return self.send_welcome_message(res, user_state["ProfileName"])

        horario_escolhido = self.normalize_time_input(text.strip())

        if not horario_escolhido:
            res.message(self.message_manager.get_invalid_time_message())
            return res

        if horario_escolhido not in HORARIOS or horario_escolhido in PAUSAS:
            res.message(self.message_manager.get_time_not_available_message())
            return res

        horarios_ocupados = self.sheet_render.get_horarios_ocupados(DAY_SHEET[dia_escolhido])

        if horario_escolhido in horarios_ocupados:
            res.message(self.message_manager.get_time_occupied_message())
            return res

        agora = datetime.now(SAO_PAULO_TZ)
        hoje_nome = WEEKDAY_TO_DIA[agora.weekday()]

        if dia_escolhido == hoje_nome:
            hora_h, min_h = map(int, horario_escolhido.split(":"))
            # Adicionar 30 minutos de antecedência mínima
            agora_mais_30 = agora + timedelta(minutes=30)
            if agora_mais_30.hour > hora_h or (agora_mais_30.hour == hora_h and agora_mais_30.minute >= min_h):
                res.message("Horário muito próximo. Agendamentos devem ser feitos com pelo menos 30 minutos de antecedência.")
                return res

        return self.confirmar_agendamento(res, user_state, dia_escolhido, horario_escolhido)

    def handle_cancelar_agendamento_init(self, res, user_state):
        """Inicia o processo de cancelamento"""
        number = user_state["number"]
        agendamentos = self.db.get_agendamentos_por_numero(number)

        if not agendamentos:
            res.message(self.message_manager.get_no_appointments_message())
            return res

        msg = self.message_manager.get_appointments_list_message(agendamentos)
        res.message(msg)
        user_state["status"] = "cancelando_agendamento"
        user_state["agendamentos"] = agendamentos
        return res

    def handle_cancelar_agendamento(self, res, user_state, text):
        """Processa o cancelamento"""
        try:
            option = int(text)
        except ValueError:
            res.message(self.message_manager.get_invalid_number_message())
            return res

        agendamentos = user_state.get("agendamentos", [])

        if option == 0:
            user_state["status"] = "main"
            return self.send_welcome_message(res, user_state["ProfileName"])

        if option < 1 or option > len(agendamentos):
            res.message("Opção inválida. Escolha um número da lista ou 0 para voltar.")
            return res

        agendamento = agendamentos[option - 1]
        dia_semana = agendamento.get('dia_semana')
        horario = agendamento.get('horario')

        if not self.db.pode_cancelar_agendamento(dia_semana, horario):
            res.message(self.message_manager.get_cannot_cancel_message(dia_semana, horario))
            return res

        number = user_state["number"]
        success = self.db.remover_agendamento(number, dia_semana, horario)

        if success:
            try:
                self.sheet_render.remover_agendamento(
                    numero=number,
                    dia_semana=dia_semana,
                    horario=horario
                )
            except Exception as e:
                print(f"Erro ao remover do Google Sheets: {e}")

            res.message(self.message_manager.get_cancel_confirmation_message(dia_semana, horario))
        else:
            res.message(self.message_manager.get_error_message())

        user_state["status"] = "finalized"
        self.db.delete_user_state(number)
        return res

    def confirmar_agendamento(self, res, user_state, dia_escolhido, horario_escolhido):
        """Confirma o agendamento"""
        number = user_state["number"]
        profile_name = user_state["ProfileName"]
        servico = user_state.get("choosen_service", "Desconhecido")
        tipo_corte = user_state.get("choosen_cut", "—")
        valor = PREÇOS_SERVICOS.get(servico, 0.00)

        success = self.sheet_render.add_agendamento(
            numero=number,
            nome=profile_name,
            servico=servico,
            tipo_corte=tipo_corte,
            horario=horario_escolhido,
            dia_semana=DAY_SHEET[dia_escolhido],
            status="confirmado",
            valor=valor
        )

        if success:
            res.message(self.message_manager.get_confirmation_message(
                dia_escolhido, horario_escolhido, servico, tipo_corte
            ))
            user_state["status"] = "finalized"
            self.db.delete_user_state(number)
        else:
            res.message(self.message_manager.get_error_message())

        return res

    def handle_quick_schedule(self, res, user_state, parts):
        """Handle quick scheduling from message format: Serviço;Tipo de Corte;Dia;Horário"""
        servico, tipo_corte, dia_sheet, horario = [p.strip() for p in parts]
        dia_sheet = dia_sheet.upper()

        # Validate service
        if servico not in PREÇOS_SERVICOS:
            res.message("Serviço inválido. Serviços disponíveis: " + ', '.join(PREÇOS_SERVICOS.keys()))
            return res

        # Validate haircut type if service is haircut
        if servico == "Corte de cabelo" and tipo_corte not in TIPOS_CORTE.values() and tipo_corte != "":
            res.message("Tipo de corte inválido. Opções: " + ', '.join(TIPOS_CORTE.values()))
            return res

        # Validate day
        if dia_sheet not in DIA_FROM_SHEET:
            res.message("Dia inválido. Use SEG, TER, QUI, SEX, SAB.")
            return res

        dia_escolhido = DIA_FROM_SHEET[dia_sheet]

        # Validate and normalize time
        horario_norm = self.normalize_time_input(horario)
        if not horario_norm or horario_norm not in HORARIOS:
            res.message("Horário inválido. Horários disponíveis: " + ', '.join(HORARIOS))
            return res

        # Check if day is in the future
        agora = datetime.now(SAO_PAULO_TZ)
        hoje_weekday = agora.weekday()
        dias_weekday = {"segunda": 0, "terça": 1, "quinta": 3, "sexta": 4, "sábado": 5}
        if dias_weekday[dia_escolhido] < hoje_weekday:
            res.message("Dia já passou. Escolha um dia futuro.")
            return res

        # Check if time is available
        horarios_ocupados = self.sheet_render.get_horarios_ocupados(DAY_SHEET[dia_escolhido])
        if horario_norm in horarios_ocupados:
            res.message("Horário ocupado.")
            return res

        # If today, check if time hasn't passed (with 30 min advance notice)
        hoje_nome = WEEKDAY_TO_DIA[agora.weekday()]
        if dia_escolhido == hoje_nome:
            hora_h, min_h = map(int, horario_norm.split(":"))
            # Adicionar 30 minutos de antecedência mínima
            agora_mais_30 = agora + timedelta(minutes=30)
            if agora_mais_30.hour > hora_h or (agora_mais_30.hour == hora_h and agora_mais_30.minute >= min_h):
                res.message("Horário muito próximo. Agendamentos devem ser feitos com pelo menos 30 minutos de antecedência.")
                return res

        # Schedule the appointment
        number = user_state["number"]
        profile_name = user_state["ProfileName"]
        valor = PREÇOS_SERVICOS.get(servico, 0.00)

        success = self.sheet_render.add_agendamento(
            numero=number,
            nome=profile_name,
            servico=servico,
            tipo_corte=tipo_corte,
            horario=horario_norm,
            dia_semana=DAY_SHEET[dia_escolhido],
            status="confirmado",
            valor=valor
        )

        if success:
            res.message(self.message_manager.get_confirmation_message(
                dia_escolhido, horario_norm, servico, tipo_corte
            ))
            user_state["status"] = "finalized"
            self.db.delete_user_state(number)
        else:
            res.message(self.message_manager.get_error_message())

        return res

    # Métodos auxiliares
    def send_welcome_message(self, res, profile_name):
        """Envia mensagem de boas-vindas"""
        res.message(self.message_manager.get_welcome_message(profile_name))
        return res

    def send_services_menu(self, res):
        """Envia menu de serviços"""
        texto = self.message_manager.get_services_menu()
        url_imagem = "https://i.ibb.co/9mskksbd/UoH82KP.jpg"
        res.message(body=texto, media=url_imagem)
        return res

    def send_cut_options(self, res):
        """Envia opções de corte"""
        res.message(self.message_manager.get_cut_options())
        return res

    def normalize_time_input(self, time_str):
        """Normaliza entrada de horário"""
        time_str = time_str.strip().lower().replace('h', ':').replace('.', ':').replace('-', ':')
        time_str = re.sub(r'\s+', '', time_str)

        word_to_num = {
            'um': '01', 'uma': '01', 'dois': '02', 'duas': '02', 'três': '03', 'tres': '03',
            'quatro': '04', 'cinco': '05', 'seis': '06', 'sete': '07', 'oito': '08',
            'nove': '09', 'dez': '10', 'onze': '11', 'doze': '12', 'treze': '13',
            'quatorze': '14', 'quinze': '15', 'dezesseis': '16', 'dezessete': '17',
            'dezoito': '18', 'dezenove': '19', 'vinte': '20', 'vinteum': '21', 'vinteuma': '21',
            'vintetrês': '23', 'vintetres': '23'
        }
        if time_str in word_to_num:
            return word_to_num[time_str] + ':00'

        time_str = re.sub(r'\b(da|das|às?|em|ponto|horas?|manhã|manha|tarde|noite)\b', '', time_str).strip()

        patterns = [
            (r'^(\d{1,2})$', lambda m: f"{int(m.group(1)):02d}:00"),
            (r'^(\d{1,2}):(\d{1,2})$', lambda m: f"{int(m.group(1)):02d}:{int(m.group(2)):02d}"),
            (r'^(\d{4})$', lambda m: f"{m.group(1)[:2]}:{m.group(1)[2:]}"),
            (r'^(\d{1,2})(\d{2})$', lambda m: f"{int(m.group(1)):02d}:{m.group(2)}"),
        ]

        for pattern, formatter in patterns:
            match = re.match(pattern, time_str)
            if match:
                try:
                    normalized = formatter(match)
                    h, m = map(int, normalized.split(':'))
                    if 0 <= h <= 23 and 0 <= m <= 59:
                        return normalized
                except:
                    continue

        return None
