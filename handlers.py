"""
Handlers for WhatsApp bot interactions
"""
import os
from messages import MessageManager
from constants import *
from utils import log_error

message_manager = MessageManager()

@log_error
def handle_main_menu(res, user_state, option, profile_name):
    if option == 1:
        user_state["status"] = "choose-service"
        return send_services_menu(res)
    elif option == 2:
        user_state["status"] = "main"
        res.message("📋 Para cancelar um agendamento, fale com a administração ou aguarde o atendimento do bot para confirmar o cancelamento.")
        return res
    elif option == 3:
        user_state["status"] = "finalized"
        res.message(message_manager.get_finalized_message())
        return res
    else:
        res.message(message_manager.get_invalid_option_message())
        return res

@log_error
def handle_service_choice(res, user_state, text):
    if text == "0":
        user_state["status"] = "main"
        return send_welcome_message(res, user_state["ProfileName"])

    entrada = str(text).strip().lower()
    ajuda = {"?", "help", "ajuda", "menu", "serviços", "servicos", "listar"}
    if entrada in ajuda:
        return send_services_menu(res)

    if entrada in {k.lower() for k in SERVICOS}:
        codigo = next(k for k in SERVICOS if k.lower() == entrada)
        servico = SERVICOS[codigo]
        user_state["choosen_service"] = servico
        if servico == "Corte de cabelo":
            user_state["status"] = "choose-cut"
            return send_cut_options(res)
        else:
            user_state["status"] = "aguardando_dia"
            res.message(message_manager.get_day_selection_message())
            return res

    nomes_servicos = {v.lower(): k for k, v in SERVICOS.items()}
    if entrada in nomes_servicos:
        codigo = nomes_servicos[entrada]
        servico = SERVICOS[codigo]
        user_state["choosen_service"] = servico
        if servico == "Corte de cabelo":
            user_state["status"] = "choose-cut"
            return send_cut_options(res)
        else:
            user_state["status"] = "aguardando_dia"
            res.message(message_manager.get_day_selection_message())
            return res

    res.message(message_manager.get_invalid_service_message())
    return res

@log_error
def handle_cut_choice(res, user_state, text):
    if text == "0":
        user_state["status"] = "main"
        return send_welcome_message(res, user_state["ProfileName"])

    if text in TIPOS_CORTE:
        user_state["choosen_cut"] = TIPOS_CORTE[text]
        user_state["status"] = "aguardando_dia"
        res.message(message_manager.get_day_selection_message())
        return res
    elif text == "4":
        user_state["status"] = "custom_cut"
        res.message(message_manager.get_custom_cut_message())
        return res
    else:
        res.message(message_manager.get_invalid_cut_option_message())
        return res

@log_error
def handle_custom_cut(res, user_state, text):
    if text == "0":
        user_state["status"] = "main"
        return send_welcome_message(res, user_state["ProfileName"])

    corte_personalizado = text.strip()
    if not corte_personalizado:
        res.message("Por favor, digite o nome do corte desejado ou 0 para voltar.")
        return res

    user_state["choosen_cut"] = corte_personalizado
    user_state["status"] = "aguardando_dia"
    res.message(message_manager.get_day_selection_message())
    return res

@log_error
def handle_dia_escolhido(res, user_state, text):
    if text == "0":
        user_state["status"] = "main"
        return send_welcome_message(res, user_state["ProfileName"])

    dias = {"1": "segunda", "2": "terça", "3": "quinta", "4": "sexta", "5": "sábado"}
    if text in dias:
        dia = dias[text]
        user_state["dia_escolhido"] = dia
        user_state["status"] = "aguardando_horario"
        return mostrar_horarios_disponiveis(res, user_state["number"], dia)
    else:
        res.message(message_manager.get_invalid_day_message())
        return res

# ============ MENSAGENS ============
@log_error
def send_welcome_message(res, profile_name):
    res.message(message_manager.get_welcome_message(profile_name))
    return res

@log_error
def send_services_menu(res):
    res.message(
        "💈 *Cardápio de Serviços – Barbearia Beleza Tropical* ✂️\n\n"
        "1️⃣ ✂️ *Corte de cabelo* — R$ 35,00\n"
        "2️⃣ 🪒 *Pezinho* — R$ 10,00\n"
        "3️⃣ 👁️ *Sobrancelha* — R$ 5,00\n"
        "4️⃣ 🌟 *Luzes* — R$ 40,00\n"
        "5️⃣ 💆🏻‍♂️ *Relaxamento* — R$ 35,00\n\n"
        "──────────────\n"
        "💬 Para agendar, digite o número do serviço desejado."
    )
    return res

@log_error
def send_cut_options(res):
    res.message(message_manager.get_cut_options())
    return res

# ============ FLUXO DE AGENDAMENTO ============
@log_error
def mostrar_horarios_disponiveis(res, number, dia_escolhido):
    from sheetrender import SheetRender  # Import here to avoid circular import
    from BarbeariaDB import BarbeariaDB
    from datetime import datetime
    import pytz

    db = BarbeariaDB()
    spreadsheet_id = os.getenv('GOOGLE_SHEETS_ID')
    sheetRender = SheetRender(db, spreadsheet_id=spreadsheet_id)

    horarios_ocupados = sheetRender.get_horarios_ocupados(DAY_SHEET[dia_escolhido])
    agora = datetime.now(pytz.timezone("Brazil/East"))
    hoje_nome = WEEKDAY_TO_DIA[agora.weekday()]

    horarios_formatados = []
    for h in HORARIOS:
        if h in PAUSAS:
            continue

        if dia_escolhido == hoje_nome:
            hora, minuto = map(int, h.split(":"))
            if (hora < agora.hour) or (hora == agora.hour and minuto <= agora.minute):
                horarios_formatados.append(f"{h} ❌ (passado)")
                continue

        if h in horarios_ocupados:
            horarios_formatados.append(f"{h} ❌ (ocupado)")
        else:
            horarios_formatados.append(f"{h} ✅")

    msg = f"⏰ *Horários disponíveis para {dia_escolhido.capitalize()}:*\n\n"
    msg += "\n".join(horarios_formatados)
    msg += "\n\n💬 *Digite exatamente o horário desejado (ex: 09:00, 15:30) ou 0 para voltar.*"
    res.message(msg)
    return res

@log_error
def handle_horario_escolhido(res, user_state, text):
    from utils import normalize_time_input
    from sheetrender import SheetRender
    from BarbeariaDB import BarbeariaDB
    from datetime import datetime
    import pytz
    import os

    print(f"🔍 DEBUG handle_horario_escolhido: Texto='{text}', Dia='{user_state.get('dia_escolhido')}'")

    if text == "0":
        print("🔍 DEBUG: Voltando ao menu principal (texto = 0)")
        user_state["status"] = "main"
        return send_welcome_message(res, user_state["ProfileName"])

    dia_escolhido = user_state.get("dia_escolhido")
    if not dia_escolhido:
        print("🔍 DEBUG: Dia não encontrado, voltando ao menu")
        res.message(message_manager.get_missing_day_message())
        user_state["status"] = "main"
        return send_welcome_message(res, user_state["ProfileName"])

    horario_escolhido = normalize_time_input(text.strip())
    print(f"🔍 DEBUG: Horário normalizado: '{horario_escolhido}' (original: '{text}')")

    if not horario_escolhido:
        print("🔍 DEBUG: Horário inválido - normalize_time_input retornou None")
        res.message(message_manager.get_invalid_time_message())
        return res

    print(f"🔍 DEBUG: Verificando se '{horario_escolhido}' está em HORARIOS: {horario_escolhido in HORARIOS}")
    print(f"🔍 DEBUG: Verificando se '{horario_escolhido}' está em PAUSAS: {horario_escolhido in PAUSAS}")

    if horario_escolhido not in HORARIOS or horario_escolhido in PAUSAS:
        print(f"🔍 DEBUG: Horário não disponível: '{horario_escolhido}'")
        res.message(message_manager.get_unavailable_time_message())
        return res

    db = BarbeariaDB()
    spreadsheet_id = os.getenv('GOOGLE_SHEETS_ID')
    sheetRender = SheetRender(db, spreadsheet_id=spreadsheet_id)
    horarios_ocupados = sheetRender.get_horarios_ocupados(DAY_SHEET[dia_escolhido])
    print(f"🔍 DEBUG: Horários ocupados para {dia_escolhido}: {horarios_ocupados}")
    print(f"🔍 DEBUG: Verificando se '{horario_escolhido}' está ocupado: {horario_escolhido in horarios_ocupados}")

    if horario_escolhido in horarios_ocupados:
        print("🔍 DEBUG: Horário já ocupado")
        res.message(message_manager.get_occupied_time_message())
        return res

    agora = datetime.now(pytz.timezone("Brazil/East"))
    hoje_nome = WEEKDAY_TO_DIA[agora.weekday()]
    print(f"🔍 DEBUG: Hoje é {hoje_nome}, dia escolhido é {dia_escolhido}")
    print(f"🔍 DEBUG: Horário atual: {agora.hour}:{agora.minute}, Horário escolhido: {horario_escolhido}")

    if dia_escolhido == hoje_nome:
        hora_h, min_h = map(int, horario_escolhido.split(":"))
        if agora.hour > hora_h or (agora.hour == hora_h and agora.minute >= min_h):
            print(f"🔍 DEBUG: Horário já passou - Agora: {agora.hour}:{agora.minute}, Escolhido: {hora_h}:{min_h}")
            res.message(message_manager.get_past_time_message())
            return res

    print(f"🔍 DEBUG: TUDO OK! Chamando confirmar_agendamento para {horario_escolhido}")
    return confirmar_agendamento(res, user_state, dia_escolhido, horario_escolhido)

@log_error
def confirmar_agendamento(res, user_state, dia_escolhido, horario_escolhido):
    from sheetrender import SheetRender
    from BarbeariaDB import BarbeariaDB
    import os

    print(f"DEBUG: confirmar_agendamento chamado para {user_state['number']} - {dia_escolhido} às {horario_escolhido}")

    db = BarbeariaDB()
    spreadsheet_id = os.getenv('GOOGLE_SHEETS_ID')
    sheetRender = SheetRender(db, spreadsheet_id=spreadsheet_id)

    number = user_state["number"]
    profile_name = user_state["ProfileName"]
    servico = user_state.get("choosen_service", "Desconhecido")
    tipo_corte = user_state.get("choosen_cut", "—")

    success = sheetRender.add_agendamento(
        numero=number,
        nome=profile_name,
        servico=servico,
        tipo_corte=tipo_corte,
        horario=horario_escolhido,
        dia_semana=DAY_SHEET[dia_escolhido],
        status="confirmado",
        valor=PREÇOS_SERVICOS.get(servico, 0.0)
    )

    if success:
        print(f"DEBUG: Agendamento BEM-SUCEDIDO para {number} - deletando estado")
        res.message(message_manager.get_confirmation_message(dia_escolhido, horario_escolhido, servico, tipo_corte))
        user_state["status"] = "finalized"
        db.reset_user_state(number)
    else:
        print(f"DEBUG: Agendamento FALHOU para {number} - estado mantido")
        res.message("❌ Erro ao confirmar agendamento. Tente novamente mais tarde.")

    return res
