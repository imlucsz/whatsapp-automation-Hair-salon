"""
Constantes da aplicação Barbearia Beleza Tropical
"""
from datetime import datetime, timedelta
import pytz

# Configurações de dias e horários
DIAS_TRABALHO = ["segunda", "terça", "quinta", "sexta", "sábado"]
HORARIOS = ["08:30", "09:00", "09:30", "10:00", "11:30", "12:00",
           "14:30", "15:00", "15:30", "16:00", "17:30", "18:00", "18:30", "19:00"]
PAUSAS = ["10:30", "11:00", "13:00", "14:00", "16:30", "17:00"]

# Mapeamentos
DAY_SHEET = {
    "segunda": "SEG", "terça": "TER", "quinta": "QUI",
    "sexta": "SEX", "sábado": "SAB"
}

DIA_FROM_SHEET = {v: k for k, v in DAY_SHEET.items()}

WEEKDAY_TO_DIA = {
    0: "segunda", 1: "terça", 2: "quarta", 3: "quinta",
    4: "sexta", 5: "sábado", 6: "domingo"
}

# Serviços e preços
SERVICOS = {
    "1": "Corte de cabelo", "2": "Pezinho", "3": "Sobrancelha",
    "4": "Luzes", "5": "Relaxamento"
}

PREÇOS_SERVICOS = {
    "Corte de cabelo": 35.00,
    "Pezinho": 10.00,
    "Sobrancelha": 5.00,
    "Luzes": 40.00,
    "Relaxamento": 35.00
}

TIPOS_CORTE = {
    "1": "Low/Mid/High Fade", "2": "Social", "3": "Americano"
}

# config time zone
SAO_PAULO_TZ = pytz.timezone("America/Sao_Paulo")

def proximo_dia_util(dia_nome):
    """Calcula o próximo dia útil"""
    hoje = datetime.now(SAO_PAULO_TZ)
    dias = {"segunda": 0, "terça": 1, "quarta": 2, "quinta": 3,
           "sexta": 4, "sábado": 5, "domingo": 6}
    alvo = dias[dia_nome]
    dias_a_mais = (alvo - hoje.weekday() + 7) % 7
    return hoje if dias_a_mais == 0 else hoje + timedelta(days=dias_a_mais)

def get_available_days():
    """Retorna lista de dias disponíveis para agendamento.
    Se não sobrar nenhum dia útil na semana atual (ex: hoje é domingo),
    mostra a semana inteira que vem, em vez de retornar lista vazia."""
    agora = datetime.now(SAO_PAULO_TZ)
    hoje_weekday = agora.weekday()

    dias_map = {"segunda": 0, "terça": 1, "quinta": 3, "sexta": 4, "sábado": 5}
    available = [dia for dia, wd in dias_map.items() if wd >= hoje_weekday]

    if not available:
        available = list(dias_map.keys())

    return available
