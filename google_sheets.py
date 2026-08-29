import json
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
import os
from dotenv import load_dotenv
import importlib

load_dotenv(override=True)
importlib.invalidate_caches()

class GoogleSheetsManager:
    def __init__(self, credentials_file=None):
        self.scope = ['https://www.googleapis.com/auth/spreadsheets']
        self.creds = self._load_credentials(credentials_file)
        self.client = gspread.authorize(self.creds)
        self.service = build('sheets', 'v4', credentials=self.creds)

    def _load_credentials(self, credentials_file=None):
        credentials_json = os.getenv('GOOGLE_SHEETS_CREDENTIALS_JSON')
        if credentials_json:
            try:
                info = json.loads(credentials_json)
                return Credentials.from_service_account_info(info, scopes=self.scope)
            except Exception as exc:
                raise ValueError(f"GOOGLE_SHEETS_CREDENTIALS_JSON inválido: {exc}") from exc

        credentials_file = credentials_file or os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credentials.json')
        if not credentials_file or not os.path.exists(credentials_file):
            raise FileNotFoundError(
                "Credenciais do Google Sheets não encontradas. Defina GOOGLE_SHEETS_CREDENTIALS_JSON "
                "ou GOOGLE_SHEETS_CREDENTIALS_FILE no .env."
            )

        return Credentials.from_service_account_file(credentials_file, scopes=self.scope)

    def apply_table_formatting(self, spreadsheet_id, sheet_id, num_rows, num_cols):
        """Aplica formatação avançada para simular tabela no Google Sheets"""
        requests = []

        # 1. Estilo do cabeçalho
        requests.append({
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1,
                          "startColumnIndex": 0, "endColumnIndex": num_cols},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.2, "green": 0.6, "blue": 0.86},
                        "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
                        "horizontalAlignment": "CENTER"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor, textFormat, horizontalAlignment)"
            }
        })

        # 2. Formatação condicional para listras (zebra)
        requests.append({
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{
                        "sheetId": sheet_id,
                        "startRowIndex": 1,
                        "endRowIndex": num_rows,
                        "startColumnIndex": 0,
                        "endColumnIndex": num_cols
                    }],
                    "booleanRule": {
                        "condition": {
                            "type": "CUSTOM_FORMULA",
                            "values": [{"userEnteredValue": "=ISEVEN(ROW())"}]
                        },
                        "format": {
                            "backgroundColor": {"red": 0.95, "green": 0.95, "blue": 0.95}
                        }
                    }
                },
                "index": 0
            }
        })

        # 3. Bordas
        requests.append({
            "updateBorders": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": num_rows,
                    "startColumnIndex": 0,
                    "endColumnIndex": num_cols
                },
                "top": {"style": "SOLID", "color": {"red": 0, "green": 0, "blue": 0}},
                "bottom": {"style": "SOLID", "color": {"red": 0, "green": 0, "blue": 0}},
                "left": {"style": "SOLID", "color": {"red": 0, "green": 0, "blue": 0}},
                "right": {"style": "SOLID", "color": {"red": 0, "green": 0, "blue": 0}},
                "innerHorizontal": {"style": "SOLID", "color": {"red": 0, "green": 0, "blue": 0}},
                "innerVertical": {"style": "SOLID", "color": {"red": 0, "green": 0, "blue": 0}}
            }
        })

        # 4. Congelar a linha de cabeçalho
        requests.append({
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {
                        "frozenRowCount": 1
                    }
                },
                "fields": "gridProperties.frozenRowCount"
            }
        })

        # 5. Ajustar largura das colunas
        column_widths = [120, 150, 100, 100, 80, 80, 80, 150]  # Larguras em pixels para cada coluna
        for i in range(num_cols):
            requests.append({
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": i,
                        "endIndex": i + 1
                    },
                    "properties": {
                        "pixelSize": column_widths[i] if i < len(column_widths) else 100
                    },
                    "fields": "pixelSize"
                }
            })

        # Enviar as solicitações
        body = {"requests": requests}
        try:
            self.service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body=body).execute()
        except Exception as e:
            print(f"Erro ao aplicar formatação avançada: {e}")

    def create_spreadsheet(self, title):
        """Cria uma nova planilha"""
        spreadsheet = self.client.create(title)
        return spreadsheet
    
    def get_spreadsheet(self, spreadsheet_id):
        """Acessa uma planilha existente"""
        return self.client.open_by_key(spreadsheet_id)
    
    def export_to_sheets(self, spreadsheet_id, data, sheet_name="Agendamentos"):
        """Exporta dados para o Google Sheets, criando abas por dia da semana com dados da semana atual"""
        import datetime
        import pytz
        try:
            spreadsheet = self.get_spreadsheet(spreadsheet_id)
        except Exception as e:
            return f"Erro ao acessar planilha: {e}"

        # Timezone de São Paulo para consistência
        tz = pytz.timezone("America/Sao_Paulo")
        hoje = datetime.datetime.now(tz)
        inicio_semana = hoje - datetime.timedelta(days=hoje.weekday())
        fim_semana = inicio_semana + datetime.timedelta(days=6)

        dias_abas = {"SEG": [], "TER": [], "QUI": [], "SEX": [], "SAB": []}

        for agendamento in data:
            dia = agendamento.get('dia_semana', '').upper()
            data_agendamento_str = agendamento.get('data_agendamento', '')
            try:
                naive_dt = datetime.datetime.strptime(data_agendamento_str, "%Y-%m-%d %H:%M:%S")
                data_agendamento = tz.localize(naive_dt, is_dst=None)  # mais seguro para horário de verão
            except Exception:
                continue

            if dia in dias_abas and inicio_semana.date() <= data_agendamento.date() <= fim_semana.date():
                dias_abas[dia].append(agendamento)

        headers = ["Número", "Nome", "Serviço", "Tipo Corte", "Dia", "Horário", "Status", "Data Agendamento"]

        for dia, agendamentos in dias_abas.items():
            try:
                worksheet = spreadsheet.worksheet(dia)
                worksheet.clear()
            except gspread.exceptions.WorksheetNotFound:
                worksheet = spreadsheet.add_worksheet(title=dia, rows=100, cols=20)

            values = [headers]
            for ag in agendamentos:
                values.append([
                    ag.get('numero', ''),
                    ag.get('nome', ''),
                    ag.get('servico', ''),
                    ag.get('tipo_corte', ''),
                    ag.get('dia_semana', ''),
                    ag.get('horario', ''),
                    ag.get('status', ''),
                    ag.get('data_agendamento', '')
                ])

            worksheet.update(values)

            # Aplicar formatação avançada para simular tabela
            self.apply_table_formatting(spreadsheet.id, worksheet.id, len(values), len(headers))

        return spreadsheet.url

    def export_banned_users(self, spreadsheet_id, banned_users, sheet_name="Banidos"):
        """Exporta lista de usuários banidos para uma aba separada"""
        try:
            spreadsheet = self.get_spreadsheet(spreadsheet_id)
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=10)

        # Limpa a planilha existente
        worksheet.clear()

        # Adiciona cabeçalhos
        headers = ["Número", "Nome", "Data Banimento", "Avisos", "Motivo"]
        worksheet.append_row(headers)

        # Adiciona dados dos usuários banidos
        for user in banned_users:
            row = [
                user.get('numero', ''),
                user.get('nome', ''),
                user.get('data_banimento', ''),
                user.get('avisos', 0),
                user.get('motivo', '')
            ]
            worksheet.append_row(row)

        # Aplicar formatação avançada
        self.apply_table_formatting(spreadsheet.id, worksheet.id, len(banned_users) + 1, 5)

        return worksheet.url

    def export_cost_data(self, spreadsheet_id, cost_data, sheet_name="Custos"):
        """Exporta dados de custos para uma aba dedicada"""
        try:
            spreadsheet = self.get_spreadsheet(spreadsheet_id)
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=10)

        worksheet.clear()

        # Cabeçalhos
        headers = ["Data", "Número", "Custo", "Tipo Mensagem", "Dentro Janela"]
        worksheet.append_row(headers)

        # Dados de custos
        for custo in cost_data:
            row = [
                custo.get('data', ''),
                custo.get('numero', ''),
                custo.get('custo', 0),
                custo.get('tipo', ''),
                custo.get('dentro_janela', False)
            ]
            worksheet.append_row(row)

        # Aplicar formatação avançada
        self.apply_table_formatting(spreadsheet.id, worksheet.id, len(cost_data) + 1, 5)

        return worksheet.url

    def create_cost_dashboard(self, spreadsheet_id, dashboard_data, sheet_name="Dashboard"):
        """Cria dashboard visual de custos e otimizações"""
        try:
            spreadsheet = self.get_spreadsheet(spreadsheet_id)
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=50, cols=15)

        worksheet.clear()

        # Título do dashboard
        worksheet.update("A1", "📊 DASHBOARD DE CUSTOS - BARBEARIA BELEZA TROPICAL")
        worksheet.format("A1", {
            "textFormat": {"bold": True, "fontSize": 14},
            "horizontalAlignment": "CENTER"
        })
        worksheet.merge_cells("A1:E1")

        # Custos atuais
        worksheet.update("A3", "💰 CUSTOS ATUAIS")
        worksheet.format("A3", {"textFormat": {"bold": True}})

        custos = dashboard_data.get('custos_atuais', {})
        worksheet.update("A4", f"Total mensal: R$ {custos.get('total_custos', 0):.2f}")
        worksheet.update("A5", f"Mensagens: {custos.get('total_mensagens', 0)}")
        worksheet.update("A6", f"Custo médio: R$ {custos.get('custo_medio', 0):.4f}")

        # Economia estimada
        worksheet.update("A8", "💸 ECONOMIA ESTIMADA")
        worksheet.format("A8", {"textFormat": {"bold": True}})

        economia = dashboard_data.get('economia_estimada', {})
        worksheet.update("A9", f"Economia mensal: R$ {economia.get('economia_mensal', 0):.2f}")
        worksheet.update("A10", f"Percentual: {economia.get('percentual_economia', 0):.1f}%")

        # Janela de 24h
        worksheet.update("A12", "⏰ JANELA DE 24H")
        worksheet.format("A12", {"textFormat": {"bold": True}})

        janela = dashboard_data.get('relatorio_janela', {})
        worksheet.update("A13", f"Dentro: {janela.get('clientes_dentro_janela', 0)} ({janela.get('percentual_dentro', 0):.1f}%)")
        worksheet.update("A14", f"Fora: {janela.get('clientes_fora_janela', 0)} ({janela.get('percentual_fora', 0):.1f}%)")
        worksheet.update("A15", f"Status: {janela.get('recomendacao', 'N/A')}")

        # Padrões de interação
        worksheet.update("A17", "📈 PADRÕES DE INTERAÇÃO")
        worksheet.format("A17", {"textFormat": {"bold": True}})

        padroes = dashboard_data.get('padroes_interacao')
        if padroes:
            worksheet.update("A18", f"Melhor horário: {padroes.get('melhor_hora_envio', 0):02d}:00")
            worksheet.update("A19", f"Melhor dia: {self._dia_semana_nome(padroes.get('melhor_dia_envio', 1))}")
        else:
            worksheet.update("A18", "Dados insuficientes")

        # Formatação geral
        try:
            # Removed set_column_width as it's not supported by gspread
            worksheet.format("A1:E1", {"backgroundColor": {"red": 0.1, "green": 0.5, "blue": 0.8}})
        except Exception as e:
            print(f"Erro ao formatar dashboard: {e}")

        return worksheet.url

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

    def export_interaction_patterns(self, spreadsheet_id, patterns_data, sheet_name="Padrões"):
        """Exporta padrões de interação para análise"""
        try:
            spreadsheet = self.get_spreadsheet(spreadsheet_id)
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=50, cols=10)

        worksheet.clear()

        headers = ["Dia da Semana", "Hora", "Total Interações"]
        worksheet.append_row(headers)

        for pattern in patterns_data:
            row = [
                self._dia_semana_nome(pattern.get('_id', {}).get('dia_semana', 1)),
                f"{pattern.get('_id', {}).get('hora', 0):02d}:00",
                pattern.get('total', 0)
            ]
            worksheet.append_row(row)

        # Aplicar formatação avançada
        self.apply_table_formatting(spreadsheet.id, worksheet.id, len(patterns_data) + 1, 3)

        return worksheet.url

    def export_clientes_fora_janela(self, spreadsheet_id, clientes_fora_janela, db=None, sheet_name="Clientes Fora da Janela"):
        """Exporta lista de clientes que passaram fora da janela de 24h"""
        try:
            spreadsheet = self.get_spreadsheet(spreadsheet_id)
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=6)

        worksheet.clear()

        # Cabeçalhos
        headers = ["Número", "Nome", "Última Interação", "Total Interações", "Dias Inativo", "Status"]
        worksheet.append_row(headers)

        # Dados dos clientes fora da janela
        for numero in clientes_fora_janela:
            # Buscar informações adicionais do cliente no banco
            nome = "Cliente"
            ultima_interacao = "N/A"
            total_interacoes = 0
            dias_inativo = "N/A"

            if db:
                try:
                    # Buscar dados do usuário no banco
                    user = db.users.find_one({'numero': numero})
                    if user:
                        # Buscar nome diretamente do perfil do usuário
                        nome = user.get('profile_name', 'Cliente')

                        # Última interação
                        if 'ultima_interacao' in user:
                            ultima_interacao = user['ultima_interacao'].strftime("%d/%m/%Y %H:%M") if user['ultima_interacao'] else "N/A"

                        # Total de interações
                        total_interacoes = user.get('total_interacoes', 0)

                        # Calcular dias inativo
                        if 'ultima_interacao' in user and user['ultima_interacao']:
                            from datetime import datetime
                            import pytz
                            tz = pytz.timezone("America/Sao_Paulo")
                            agora = datetime.now(tz)
                            if user['ultima_interacao'].tzinfo is None:
                                user['ultima_interacao'] = tz.localize(user['ultima_interacao'])
                            dias_inativo = (agora - user['ultima_interacao']).days
                except Exception as e:
                    print(f"Erro ao buscar dados do cliente {numero}: {e}")

            row = [
                numero,
                nome,
                ultima_interacao,
                total_interacoes,
                dias_inativo,
                "Precisa orientação"
            ]
            worksheet.append_row(row)

        # Aplicar formatação avançada
        self.apply_table_formatting(spreadsheet.id, worksheet.id, len(clientes_fora_janela) + 1, 6)

        return worksheet.url
