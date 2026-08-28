"""
Utilitários e decorators da aplicação Barbearia Beleza Tropical
"""
from functools import wraps
from flask import request
from twilio.twiml.messaging_response import MessagingResponse
import re

def log_error(func):
    """Decorator para logging de erros"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            print(f"Error in {func.__name__}: {str(e)}")
            raise
    return wrapper

def check_ban(db):
    """Decorator para verificar se usuário está banido"""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            number = request.form.get("From", "").replace("whatsapp:", "")
            number = normalizar_numero(number)
            if db.usuario_banido(number):
                avisos = db.get_banido_avisos(number) if hasattr(db, 'get_banido_avisos') else 0
                if avisos < 2:
                    if hasattr(db, 'increment_banido_avisos'):
                        db.increment_banido_avisos(number)
                    if hasattr(db, 'remover_agendamentos_por_numero'):
                        db.remover_agendamentos_por_numero(number)
                    res = MessagingResponse()
                    res.message("⚠️ Você está impedido de utilizar nossos serviços. Para mais informações, entre em contato com a administração.")
                    return str(res)
                else:
                    if hasattr(db, 'remover_agendamentos_por_numero'):
                        db.remover_agendamentos_por_numero(number)
                    res = MessagingResponse()
                    return str(res)  # Return empty response for banned users with 2+ warnings
            return f(*args, **kwargs)
        return wrapper
    return decorator

def normalizar_numero(numero):
    """Normaliza número de telefone"""
    numero = str(numero).replace("whatsapp:", "").replace("+", "")
    if numero.startswith("55"):
        return "+" + numero
    elif numero.startswith("1") or numero.startswith("2"):
        return "+55" + numero
    return "+55" + numero[-11:]

def normalize_time_input(time_str):
    """Normaliza entrada de horário"""
    return TimeManager.normalize_time_input(time_str)

class NumberManager:
    """Classe para gerenciar números de telefone"""

    @staticmethod
    def normalize_phone_number(numero):
        """Normaliza número de telefone"""
        return normalizar_numero(numero)

    @staticmethod
    def is_valid_phone_number(numero):
        """Valida se é um número de telefone válido"""
        # Remove whatsapp: prefix if present
        numero = numero.replace("whatsapp:", "").replace("+", "")

        # Check if it's a valid Brazilian number
        if len(numero) == 11 and numero.isdigit():
            return True
        elif len(numero) == 13 and numero.startswith("55") and numero[2:].isdigit():
            return True
        return False

class TimeManager:
    """Classe para gerenciar operações de tempo"""

    @staticmethod
    def normalize_time_input(time_str):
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

    @staticmethod
    def is_valid_time(time_str):
        """Valida se é um horário válido"""
        normalized = TimeManager.normalize_time_input(time_str)
        return normalized is not None

class ValidationManager:
    """Classe para gerenciar validações"""

    @staticmethod
    def validate_service_choice(choice):
        """Valida escolha de serviço"""
        return choice in ["1", "2", "3", "4", "5"]

    @staticmethod
    def validate_cut_choice(choice):
        """Valida escolha de tipo de corte"""
        return choice in ["1", "2", "3", "4"]

    @staticmethod
    def validate_day_choice(choice):
        """Valida escolha de dia"""
        return choice in ["1", "2", "3", "4", "5"]

    @staticmethod
    def validate_menu_option(choice):
        """Valida opção do menu principal"""
        return choice in ["1", "2", "3"]

    @staticmethod
    def is_numeric(text):
        """Verifica se texto é numérico"""
        try:
            int(text)
            return True
        except ValueError:
            return False
