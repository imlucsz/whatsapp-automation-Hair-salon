from twilio.twiml.messaging_response import MessagingResponse
from datetime import datetime
import os
from dotenv import load_dotenv
import importlib

load_dotenv(override=True)
importlib.invalidate_caches()


class SheetRender:
    def __init__(self, db, spreadsheet_id=None):
        self.db = db  # Agora recebe db como parâmetro
        self.cache = None  # Cache for appointments data
        self.spreadsheet_id = spreadsheet_id or os.getenv('GOOGLE_SHEETS_ID')
        if self.spreadsheet_id:
            from google_sheets import GoogleSheetsManager
            self.google_sheets = GoogleSheetsManager()
        else:
            self.google_sheets = None

    def get_horarios_ocupados(self, dia_semana):
        """Obtém todos os horários ocupados para um determinado dia"""
        try:
            # Use cache if available
            if self.cache is not None:
                print("[CACHE] Usando cache de agendamentos em get_horarios_ocupados")
                agendamentos = self.cache
            else:
                agendamentos = self.db.get_all_agendamentos()
                self.cache = agendamentos
            
            # Filtrar agendamentos pelo dia da semana e status confirmado
            horarios_ocupados = []
            for ag in agendamentos:
                if (ag.get("dia_semana", "").upper() == dia_semana.upper() and 
                    ag.get("status", "").lower() == "confirmado"):
                    horarios_ocupados.append(ag.get("horario", ""))
            
            return horarios_ocupados
            
        except Exception as e:
            print(f"Erro ao obter horários ocupados: {e}")
            return []



    def serve_sheet(self, res: MessagingResponse):
        """Exporta agendamentos para Google Sheets e envia o link"""
        try:
            result = self.export_to_google_sheets()
            if result.startswith("https://"):
                msg = f"📊 *PLANILHA DE AGENDAMENTOS* 📊\n\n✅ Exportada com sucesso!\n\n🔗 Link: {result}"
            else:
                msg = f"❌ Erro ao exportar: {result}"
            res.message(msg)
            return res
        except Exception as e:
            res.message(f"❌ Erro ao gerar planilha: {str(e)}")
            return res

    def export_to_google_sheets(self):
        """Exporta agendamentos, usuários banidos e clientes fora da janela para Google Sheets"""
        if not self.google_sheets:
            return "Google Sheets não configurado"

        try:
            agendamentos = self.db.get_all_agendamentos()
            url = self.google_sheets.export_to_sheets(self.spreadsheet_id, agendamentos)

            # Atualizar aba de banidos
            self.update_banned_users_sheet()

            # Exportar clientes fora da janela de 24h
            clientes_fora_janela = self.db.get_clientes_fora_janela()
            if clientes_fora_janela:
                self.google_sheets.export_clientes_fora_janela(
                    self.spreadsheet_id,
                    clientes_fora_janela,
                    db=self.db,  # Passar o banco de dados para buscar informações detalhadas
                    sheet_name="Clientes Fora da Janela"
                )

            return url
        except Exception as e:
            return f"Erro ao exportar agendamentos: {str(e)}"

    def update_banned_users_sheet(self):
        """Atualiza a aba de usuários banidos no Google Sheets"""
        if not self.google_sheets:
            return

        try:
            # Obter lista de usuários banidos do banco
            banned_users = self.db.banidos.find({}).sort("data_banimento", -1)
            banned_users = list(banned_users)

            spreadsheet = self.google_sheets.get_spreadsheet(self.spreadsheet_id)
            worksheet = spreadsheet.worksheet("Banidos")
        except Exception:
            worksheet = spreadsheet.add_worksheet(title="Banidos", rows=100, cols=5)

        # Limpar a planilha existente
        worksheet.clear()

        # Adicionar cabeçalhos
        headers = ["Número", "Data Banimento", "Motivo", "Avisos"]
        worksheet.append_row(headers)

        # Adicionar dados dos usuários banidos
        for user in banned_users:
            row = [
                user.get('numero', ''),
                user.get('data_banimento', ''),
                user.get('motivo', ''),
                user.get('avisos', 0)
            ]
            worksheet.append_row(row)

    def export_banned_users(self):
        """Exporta lista de usuários banidos para Google Sheets"""
        if not self.google_sheets:
            return "Google Sheets não configurado"

        try:
            # Get banned users from database
            banned_users = self.db.get_banned_users()  # Assuming this method exists
            return self.google_sheets.export_banned_users(self.spreadsheet_id, banned_users)
        except Exception as e:
            return f"Erro ao exportar banidos: {str(e)}"

    def add_agendamento(self, numero, nome, servico, tipo_corte, horario, dia_semana, status="confirmado", valor=None):
        try:
            # Usar o banco de dados para adicionar o agendamento
            success = self.db.add_agendamento(
                numero=numero,
                nome=nome,
                servico=servico,
                tipo_corte=tipo_corte,
                horario=horario,
                dia_semana=dia_semana,
                status=status,
                valor=valor
            )
            if success:
                self.cache = None  # Invalidate cache on new appointment
            return success
        except Exception as e:
            print(f"Erro ao adicionar agendamento via SheetRender: {e}")
            return False

    def desmarcar_agendamento(self, numero, horario, dia_semana):
        try:
            # Usar o banco de dados para desmarcar o agendamento
            success = self.db.desmarcar_agendamento(
                numero=numero,
                horario=horario,
                dia_semana=dia_semana
            )
            if success:
                self.cache = None  # Invalidate cache on descheduling
            return success
        except Exception as e:
            print(f"Erro ao desmarcar agendamento via SheetRender: {e}")
            return False
