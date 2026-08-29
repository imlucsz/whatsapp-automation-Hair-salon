"""
Gerenciador de mensagens da Barbearia Beleza Tropical
"""
from constants import get_available_days, SAO_PAULO_TZ, WEEKDAY_TO_DIA
from datetime import datetime
import pytz

class MessageManager:
    """Classe responsável por gerenciar todas as mensagens do bot"""

    @staticmethod
    def get_welcome_message(profile_name):
        """Mensagem de boas-vindas"""
        return (
            f"👋 Olá, *{profile_name.capitalize()}*! Eu sou 🤖 *Sadrakinho*, seu atendente virtual da ✂️ *Barbearia Beleza Tropical* 💇🏻‍♂️\n\n"
            "📍 *Estamos te esperando no endereço:*\n"
            "*R. Fernando de Noronha, 351 – Jardim Santa Helena – Poá/SP*\n"
            "Escolha uma opção abaixo:\n\n"
            "💈 1️⃣ Serviços e cortes\n"
            "❌ 2️⃣ Cancelar agendamento\n"
            "🔚 3️⃣ Finalizar atendimento\n\n"
            "──────────────\n"
            "💬 *Digite o número da opção desejada* 👇"
        )

    @staticmethod
    def get_services_menu():
        """Menu de serviços"""
        return (
            "💈 *Cardápio de Serviços – Barbearia Beleza Tropical* ✂️\n\n"
            "1️⃣ ✂️ *Corte de cabelo* — R$ 35,00\n"
            "2️⃣ 🪒 *Pezinho* — R$ 10,00\n"
            "3️⃣ 👁️ *Sobrancelha* — R$ 5,00\n"
            "4️⃣ 🌟 *Luzes* — R$ 40,00\n"
            "5️⃣ 💆🏻‍♂️ *Relaxamento* — R$ 35,00\n\n"
            "──────────────\n"
            "💬 Para agendar, digite o número do serviço desejado."
        )
        

    @staticmethod
    def get_cut_options():
        """Opções de corte de cabelo"""
        return (
            "💈 *Escolha o seu corte de cabelo* 💈\n\n"
            "✂️ 1️⃣ 🪒Low / Mid / High Fade📏\n"
            "✂️ 2️⃣ Social🤵\n"
            "✂️ 3️⃣ Americano 🇺🇸\n"
            "✂️ 4️⃣ Outro (digite o nome do corte)\n\n"
            "Digite o número ou escreva o nome do corte desejado."
        )

    @staticmethod
    def get_day_selection_message():
        """Mensagem de seleção de dias"""
        available_days = get_available_days()
        if not available_days:
            return "Não há dias disponíveis para agendamento nesta semana. Tente novamente na próxima semana."

        dia_options = {
            "segunda": "📅 1️⃣ Segunda-feira",
            "terça": "📅 2️⃣ Terça-feira",
            "quinta": "📅 3️⃣ Quinta-feira",
            "sexta": "📅 4️⃣ Sexta-feira",
            "sábado": "📅 5️⃣ Sábado"
        }
        msg = "Escolha o dia da semana:\n\n"
        for dia in available_days:
            if dia in dia_options:
                msg += dia_options[dia] + "\n"
        return msg

    @staticmethod
    def get_horarios_message(horarios_formatados):
        """Mensagem de horários disponíveis"""
        msg = "⏰ *Horários disponíveis:*\n\n"
        msg = ">⚠️ *Atenção:* Agendamentos devem ser feitos com pelo menos *30 MINUTOS* de antecedência.\n\n"
        msg += "\n".join(horarios_formatados)
        msg += "\n\n💬 *Digite exatamente o horário desejado (ex: 09:00, 15:30).*"
        return msg

    @staticmethod
    def get_confirmation_message(dia_escolhido, horario_escolhido, servico, tipo_corte):
        """Mensagem de confirmação de agendamento"""
        return (
            "✅ *Agendamento confirmado!*\n\n"
            f"📅 Dia: {dia_escolhido.capitalize()}\n"
            f"⏰ Horário: {horario_escolhido}\n"
            f"💈 Serviço: {servico}\n"
            f"✂️ Corte: {tipo_corte}\n\n"
            "📍 *Endereço:*\n"
            "*R. Fernando de Noronha, 351 – Jardim Santa Helena – Poá/SP*\n"
            "*CEP: 08553-700*\n\n"
            "Obrigado pela preferência! Volte sempre! 😎"
            "> Caso deseje cancelar, o cancelamento é permitido com até 1 hora de antecedência!"
        
        )

    @staticmethod
    def get_cancel_confirmation_message(dia_semana, horario):
        """Mensagem de confirmação de cancelamento"""
        return (
            "✅ *Agendamento cancelado com sucesso!*\n\n"
            f"📅 *{dia_semana} às {horario}*\n\n"
            "Esperamos te ver em uma próxima oportunidade! 😊"
        )

    @staticmethod
    def get_no_appointments_message():
        """Mensagem quando não há agendamentos"""
        return (
            "❌ *Você não possui agendamentos confirmados.*\n\n"
            "Para fazer um novo agendamento, escolha a opção 1 no menu principal."
        )

    @staticmethod
    def get_appointments_list_message(agendamentos):
        """Mensagem com lista de agendamentos para cancelamento"""
        msg = "📋 *Seus agendamentos confirmados:*\n\n"
        for i, agendamento in enumerate(agendamentos, 1):
            dia_semana = agendamento.get('dia_semana', 'N/A')
            horario = agendamento.get('horario', 'N/A')
            servico = agendamento.get('servico', 'N/A')
            msg += f"{i}️⃣ *{dia_semana} às {horario}* - {servico}\n"
        msg += "\n💬 *Digite o número do agendamento que deseja cancelar ou 0 para voltar ao menu:*"
        return msg

    @staticmethod
    def get_cannot_cancel_message(dia_semana, horario):
        """Mensagem quando não pode cancelar"""
        return (
            "❌ *Não é possível cancelar este agendamento.*\n\n"
            f"📅 *{dia_semana} às {horario}*\n\n"
            "⚠️ O cancelamento deve ser feito com pelo menos 1 hora de antecedência."
        )

    @staticmethod
    def get_invalid_option_message():
        """Mensagem de opção inválida"""
        return "Opção inválida. Escolha uma opção válida."

    @staticmethod
    def get_invalid_number_message():
        """Mensagem de número inválido"""
        return "Por favor, digite um número válido!"

    @staticmethod
    def get_invalid_service_message():
        """Mensagem de serviço inválido"""
        return "Serviço inválido. Digite um número de 1 a 5 ou envie ? para ver os serviços novamente."

    @staticmethod
    def get_invalid_day_message():
        """Mensagem de dia inválido"""
        return "Dia inválido. Escolha um dia disponível."

    @staticmethod
    def get_missing_day_message():
        """Mensagem quando o dia não foi informado"""
        return "Dia não informado. Escolha um dia disponível."

    @staticmethod
    def get_invalid_time_message():
        """Mensagem de horário inválido"""
        return "Horário inválido. Escolha um horário listado ✅."

    @staticmethod
    def get_time_not_available_message():
        """Mensagem de horário não disponível"""
        return "Esse horário não está disponível, escolha um dos listados acima ✅."

    @staticmethod
    def get_unavailable_time_message():
        """Alias para mensagem de horário não disponível"""
        return MessageManager.get_time_not_available_message()

    @staticmethod
    def get_time_occupied_message():
        """Mensagem de horário ocupado"""
        return "Esse horário já está ocupado. Por favor, escolha outro horário."

    @staticmethod
    def get_occupied_time_message():
        """Alias para mensagem de horário ocupado"""
        return MessageManager.get_time_occupied_message()

    @staticmethod
    def get_time_passed_message():
        """Mensagem de horário já passou"""
        return "Esse horário já passou. Por favor, escolha outro horário."

    @staticmethod
    def get_past_time_message():
        """Alias para mensagem de horário já passado"""
        return MessageManager.get_time_passed_message()

    @staticmethod
    def get_finalized_message():
        """Mensagem de atendimento finalizado"""
        return "Atendimento finalizado. Se precisar, é só chamar! 🤖✂️"

    @staticmethod
    def get_banned_message():
        """Mensagem para usuário banido"""
        return ( "⚠️ Você está impedido de utilizar nossos serviços. Para mais informações, entre em contato com a administração. Zero tolerância a maus comportamentos!🚫 \n\n"
        "\n\n  caso tenha sido banido injustamente, clique aqui: https://wa.me/   numero do adm    8?text=Ol%C3%A1%21%20Fui%20banido%20injustamente%2C%20poder%C3%ADamos%20conversar%3F"
        )
    @staticmethod
    def get_error_message():
        """Mensagem de erro genérico"""
        return "❌ Erro interno. Tente novamente mais tarde."

    @staticmethod
    def get_custom_cut_message():
        """Mensagem para solicitar nome do corte personalizado"""
        return "Digite o nome do corte desejado:"

    @staticmethod
    def get_invalid_cut_option_message():
        """Mensagem para opção inválida no menu de cortes"""
        return "Opção inválida. Escolha 1-4 ou 0 para voltar."
