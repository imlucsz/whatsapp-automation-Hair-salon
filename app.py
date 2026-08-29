import os
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
from datetime import datetime
from dotenv import load_dotenv
from functools import *
from sheetrender import SheetRender
from adminManager import AdminManager
from BarbeariaDB import BarbeariaDB
from google_sheets import *
from messages import MessageManager
from constants import *
from utils import log_error, normalizar_numero
from handlers import (
    handle_main_menu, handle_service_choice, handle_cut_choice, handle_dia_escolhido,
    send_welcome_message, handle_horario_escolhido, handle_custom_cut
)

import importlib
import pytz



load_dotenv(override=True)
importlib.invalidate_caches()


account_sid = os.getenv('TWILIO_ACCOUNT_SID')
auth_token = os.getenv('TWILIO_AUTH_TOKEN')
twilio_client = Client(account_sid, auth_token)

app = Flask(__name__)
db = BarbeariaDB()

spreadsheet_id = os.getenv('GOOGLE_SHEETS_ID')
sheetRender = SheetRender(db, spreadsheet_id=spreadsheet_id)

admin_manager = AdminManager(sheetRender, admins=[
    "+5511949449900"  
], twilio_client=twilio_client)

message_manager = MessageManager()


# ============ ROTA PRINCIPAL ============
@app.route("/", methods=["GET", "POST"])
@log_error
def reply():
    text = request.form.get("Body", "").strip()
    number = request.form.get("From", "").replace("whatsapp:", "")
    number = normalizar_numero(number)
    profile_name = request.form.get("ProfileName") or "Cliente"
    message_sid = request.form.get("MessageSid") or request.form.get("SmsMessageSid")

    # 🔥 LOGS DETALHADOS
    print(f"🎯🎯🎯 NOVA MENSAGEM RECEBIDA 🎯🎯🎯")
    print(f"📱 Número: {number}")
    print(f"💬 Texto: '{text}'")
    print(f"👤 Nome: {profile_name}")

    res = MessagingResponse()

    user_state = db.get_user_state(number)

  
    if user_state and message_sid and user_state.get("last_message_sid") == message_sid:
        print(f"🔁 MENSAGEM DUPLICADA (retry do Twilio) IGNORADA: {message_sid}")
        return str(MessagingResponse())

    if not user_state or user_state.get("status") in ("finalized", "start", "welcome", "none", None):
        if user_state:
            db.reset_user_state(number)
        user_state = {
            "number": number,
            "ProfileName": profile_name,
            "channel": "whatsapp",
            "status": "main",
            "messages": [],
            "last_message_sid": message_sid
        }
        db.save_user_state(number, user_state)
        print(f"👋 USUÁRIO SEM ESTADO / FINALIZADO: {number}. ENVIANDO WELCOME")
        response = send_welcome_message(res, profile_name)
        return str(response)

    status = user_state.get("status", "main")
    print(f"🔍 DEBUG: Status atual: '{status}', Texto recebido: '{text}'")

    # 🔥 VALIDAÇÃO DO ESTADO
    valid_statuses = ["main", "choose-service", "choose-cut", "custom_cut", "aguardando_dia", "aguardando_horario", "finalized"]
    if status not in valid_statuses:
        print(f"⚠️ ESTADO INVÁLIDO: {status}. RESETANDO PARA 'main'")
        user_state["status"] = "main"
        status = "main"
        db.save_user_state(number, user_state)

   
    if admin_manager.is_admin(number):
        print("👑 USUÁRIO É ADMIN")
        return str(admin_manager.process_message(number, text))

    # Check if banned - SILÊNCIO TOTAL
    if db.usuario_banido(number):
        print(f"🚫 USUÁRIO BANIDO: {number} - SILÊNCIO TOTAL")
        return str(res)  # Retorno vazio = zero custo

    # 🔥🔥🔥 TRATAMENTO DE MENSAGENS VAZIAS 🔥🔥🔥
    if text == "" or text is None:
        print("🎯 MENSAGEM VAZIA DETECTADA - ENVIANDO MENU PRINCIPAL")
        user_state["status"] = "main"
        user_state["last_message_sid"] = message_sid
        db.save_user_state(number, user_state)
        return str(send_welcome_message(res, profile_name))

    if text == "0":
        user_state["status"] = "main"
        user_state["last_message_sid"] = message_sid
        db.save_user_state(number, user_state)
        return str(send_welcome_message(res, profile_name))

    # PROCESSAMENTO NORMAL POR STATUS
    if status == "main":
        try:
            option = int(text)
            response = handle_main_menu(res, user_state, option, profile_name)
        except ValueError:
            res.message("❌ Por favor, digite APENAS o número da opção:\n\n1️⃣ Serviços e cortes\n2️⃣ Cancelar agendamento\n3️⃣ Finalizar atendimento")
            response = res

    elif status == "choose-service":
        response = handle_service_choice(res, user_state, text)

    elif status == "choose-cut":
        response = handle_cut_choice(res, user_state, text)

    elif status == "custom_cut":
        response = handle_custom_cut(res, user_state, text)

    elif status == "aguardando_dia":
        response = handle_dia_escolhido(res, user_state, text)

    elif status == "aguardando_horario":
        print(f"🔍 DEBUG: Chamando handle_horario_escolhido com texto: '{text}'")
        response = handle_horario_escolhido(res, user_state, text)

    elif status == "finalized":
        res.message("Atendimento finalizado. Se precisar, é só chamar! 🤖✂️")
        response = res

    else:
        res.message("Desculpe, não entendi. Voltando ao menu principal.")
        user_state["status"] = "main"
        response = send_welcome_message(res, profile_name)

    # Save user state
    if user_state.get("status") == "finalized":
        db.reset_user_state(number)
        print(f"🧹 ESTADO RESETADO PARA {number} APÓS FINALIZAÇÃO")
    else:
        user_state["messages"].append({"text": text, "date": datetime.now(pytz.timezone("Brazil/East"))})
        user_state["last_message_sid"] = message_sid
        db.save_user_state(number, user_state)

    print(f"✅ RESPOSTA ENVIADA | Novo estado: {user_state.get('status')}")
    return str(response)

if __name__ == '__main__':
    app.run(debug=False)
    