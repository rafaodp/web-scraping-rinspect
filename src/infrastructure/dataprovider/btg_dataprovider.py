import logging
import time
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from src.domain.pericia import Pericia
import re

logger = logging.getLogger(__name__)


class BtgDataProvider:
    def __init__(self, driver, ):
        self.driver = driver
        self.wait = WebDriverWait(self.driver, 12)

    # ====================== LOGIN ======================
    def login(self, login_url: str, username: str, password: str):
        self.driver.get(login_url)
        email_input = self.wait.until(EC.presence_of_element_located((By.NAME, "email")))
        email_input.clear()
        email_input.send_keys(username)

        password_input = self.driver.find_element(By.NAME, "senha")
        password_input.clear()
        password_input.send_keys(password)

        self.driver.find_element(By.ID, "enter").click()
        print("✅ Login enviado com sucesso!")

    # ====================== RASPAGEM ======================
    def raspar(self):
        pericia_lista = []
        wait = self.wait

        # === Acessa seguradora ===
        seguradora_btn = wait.until(
            EC.presence_of_all_elements_located((
                By.XPATH,
                "//div[contains(@class, 'insp360-mouse-link') and contains(@class, 'clients')]"
            ))
        )[0]
        seguradora_btn.click()

        # === Seleciona aba "Aguardando Aceite" ===
        div_aguardando_aceite = wait.until(
            EC.element_to_be_clickable((
                By.XPATH,
                "//div[@ng-click='filtrarInspecoesPorContador(contador.agu_aceite_prest)']"
            ))
        )
        div_aguardando_aceite.click()

        # div_em_andamento = wait.until(
        #     EC.element_to_be_clickable((
        #         By.XPATH,
        #         "//div[@ng-click='filtrarInspecoesEmAndamento()']"
        #     ))
        # )

        # self.driver.execute_script("arguments[0].click();", div_em_andamento)

        # # === Seleciona aba "Sem Agendamento" ===
        # div_sem_agendamento = wait.until(EC.element_to_be_clickable((
        #     By.XPATH,
        #     "//div[contains(@class, 'panel-heading')]"
        #     "[.//span[contains(text(), 'Sem Agendamento')]]"
        #     "/following-sibling::div[contains(@class, 'panel-body')]"
        #     "//div[contains(@ng-click, 'filtrarInspecoesSemAgendamento')]"
        # )))
        # div_sem_agendamento.click()

        # === Tabela principal ===
        wait.until(EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "table.insp360-grid-primeira-tabela"))
        )

        # --- função auxiliar ---
        def extrair_pericias_da_pagina():
            print("🔄 Extraindo dados da página...")

            # Aguarda a tabela estar presente e visível
            time.sleep(1)  # Pequeno delay para garantir carregamento

            tbody = self.driver.find_element(By.CSS_SELECTOR, "table.insp360-grid-primeira-tabela tbody")
            linhas = tbody.find_elements(By.TAG_NAME, "tr")

            print(f"📊 {len(linhas)} registros encontrados nesta página")

            for index, linha in enumerate(linhas, start=1):
                try:
                    # === PRIMEIRO: Clica na linha para abrir o modal ===
                    primeira_celula = linha.find_element(By.TAG_NAME, "td")
                    primeira_celula.click()
                    print("🖱️ Clicou na linha para abrir modal")

                    # Aguarda o modal abrir
                    modal = wait.until(EC.visibility_of_element_located(
                        (By.CSS_SELECTOR, 'div[ng-show-360="exibeModal"]')
                    ))
                    print("✅ Modal aberto com sucesso")

                    wait.until(EC.presence_of_all_elements_located(
                        (By.XPATH, "//span[@class='insp360-exibe-textarea ng-binding']")
                    ))

                    # === SEGUNDO: coleta de dados do modal (aba Informações) ===
                    titulo = modal.find_element(
                        By.CSS_SELECTOR,
                        "h3.insp360-cor-cinza.insp360-padding-top-5.ng-binding"
                    ).text

                    match = re.search(r"#\w+", titulo)

                    identificador_unico = match.group(0) if match else None

                    # === coleta de dados ===
                    seguradora_nome = modal.find_elements(
                        By.CSS_SELECTOR,
                        'span[ng-if="campo == campoDinamicoResumo.seguradora"]')[1].text

                    numero_proposta = modal.find_elements(
                        By.CSS_SELECTOR,
                        'span[ng-if="campo == campoDinamicoResumo.numero_proposta"]')[1].text

                    numero_apolice = modal.find_elements(
                        By.CSS_SELECTOR,
                        'span[ng-if="campo == campoDinamicoResumo.numero_apolice"]')[1].text


                    rows = modal.find_elements(By.XPATH, ".//div[contains(@class,'row')]")

                    dados = {}

                    for row in rows:
                        try:
                            labels = row.find_elements(By.XPATH, ".//div[contains(@class,'insp360-form-2-label')]")
                            valores = row.find_elements(By.XPATH,
                                                        ".//div[contains(@class,'insp360-form-2-cell') and not(contains(@class,'label'))]")

                            for i in range(min(len(labels), len(valores))):
                                campo = labels[i].text.strip()
                                valor = valores[i].text.strip()

                                if campo:
                                    dados[campo] = valor

                        except Exception as e:
                            continue

                    print(dados)

                    # Coleta os dados com tratamento de erro para índices
                    try:
                        area_segurada_total = dados.get("Área segurada (ha)", "")
                        numero_sinistro = dados.get("N° Sinistro", "")
                        data_aviso_sinistro = dados.get("Solicitação", "")
                        data_ocorrencia = dados.get("Data do evento", "")
                        evento = dados.get("Evento ocorrido", "")
                        cultura = dados.get("Prod. Comercial", "")
                        produtividade_estimada = dados.get("Prod. Estimada", "")
                        numero_aviso = dados.get("Nº de Pedido", "")
                        cobertura_sinistrada = dados.get("Cobertura Sinistrada", "")
                    except IndexError as e:
                        print(f"⚠️ Erro de índice ao coletar spans: {e}")
                        # Define valores padrão em caso de erro
                        area_segurada_total = numero_sinistro = data_aviso_sinistro = data_ocorrencia = ""
                        evento = cultura = produtividade_estimada = numero_aviso = cobertura_sinistrada = ""

                    div_proponente = modal.find_element(
                        By.XPATH, "//div[contains(@ng-repeat, 'proponente in modal.proponentes')]"
                    )
                    linha_nome_telefone = div_proponente.find_element(By.CSS_SELECTOR, 'div.row')
                    nome_proponente = linha_nome_telefone.find_elements(By.TAG_NAME, 'div')[1].text
                    telefone_proponente = linha_nome_telefone.find_elements(By.TAG_NAME, 'div')[3].text

                    cpf_cnpj_proponente = div_proponente.find_element(
                        By.XPATH,
                        ".//span[normalize-space(text())='CPF/CNPJ']/ancestor::div[contains(@class,'row')]/div[contains(@class,'col-xs-52')]//span"
                    ).text

                    nome_corretor = modal.find_elements(
                        By.CSS_SELECTOR,
                        'span[ng-show-360="modal.corretor.telefones.length == 0"]')[1].text

                    # === TERCEIRO: Clica na aba "Local do Risco" ===
                    print("📍 Navegando para aba 'Local do Risco'...")

                    # Localiza a aba "Local do Risco" pelo texto
                    aba_local_risco = wait.until(EC.element_to_be_clickable((
                        By.XPATH,
                        "//ul[contains(@class, 'nav-tabs')]//a[contains(., 'Local do Risco')]"
                    )))
                    aba_local_risco.click()
                    print("✅ Clicou na aba 'Local do Risco'")

                    # Aguarda o conteúdo da aba carregar
                    time.sleep(1)

                    # === QUARTO: Extrai UF e Município da aba Local do Risco ===
                    municipio = ""
                    uf = ""

                    try:
                        # Encontra a última div com classe "row" dentro da seção de Local do Risco
                        # Esta é a linha que contém Estado e Município
                        ultima_linha = modal.find_element(By.XPATH,
                                                          ".//div[contains(@class, 'insp360-form')]//div[contains(@class, 'row')][last()]"
                                                          )

                        # Pega todas as divs com ng-binding dentro da última linha
                        elementos = ultima_linha.find_elements(By.CLASS_NAME, 'ng-binding')

                        # A segunda div contém o Estado (UF)
                        if len(elementos) >= 2:
                            uf = elementos[1].text.strip()
                            print(f"📍 UF encontrada: '{uf}'")

                        # A quarta div contém o Município
                        if len(elementos) >= 4:
                            municipio = elementos[3].text.strip()
                            print(f"🏙️ Município encontrado: '{municipio}'")

                    except Exception as e:
                        print(f"⚠️ Erro ao buscar UF e Município: {e}")
                        # Tenta método alternativo caso o primeiro falhe
                        try:
                            linhas_local_risco = modal.find_elements(By.XPATH, ".//div[contains(@class, 'row')]")
                            for linha_div in linhas_local_risco:
                                if "Estado" in linha_div.text:
                                    elementos = linha_div.find_elements(By.CLASS_NAME, 'ng-binding')
                                    if len(elementos) >= 2:
                                        uf = elementos[1].text.strip()
                                if "Município" in linha_div.text:
                                    elementos = linha_div.find_elements(By.CLASS_NAME, 'ng-binding')
                                    if len(elementos) >= 4:
                                        municipio = elementos[3].text.strip()
                        except Exception as e2:
                            print(f"⚠️ Método alternativo também falhou: {e2}")

                    # Validação dos dados
                    if len(uf) > 2:
                        print(f"⚠️ UF muito longa: '{uf}', truncando para 2 caracteres")
                        uf = uf[:2]

                    if len(municipio) > 100:
                        print(f"⚠️ Município muito longo: '{municipio}', truncando")
                        municipio = municipio[:100]

                    pericia = Pericia(
                        seguradora_nome=seguradora_nome,
                        numero_proposta=numero_proposta,
                        numero_apolice=numero_apolice,
                        area_segurada_total=area_segurada_total,
                        numero_sinistro=numero_sinistro,
                        data_aviso_sinistro=data_aviso_sinistro,
                        data_ocorrencia=data_ocorrencia,
                        evento=evento,
                        cultura=cultura,
                        produtividade_estimada=produtividade_estimada,
                        numero_aviso=numero_aviso,
                        cobertura_sinistrada=cobertura_sinistrada,
                        nome_proponente=nome_proponente,
                        telefone_proponente=telefone_proponente,
                        cpf_cnpj_proponente=cpf_cnpj_proponente,
                        nome_corretor=nome_corretor,
                        municipio=municipio,
                        uf=uf,
                        identificador_unico=identificador_unico
                    )

                    pericia_lista.append(pericia)
                    print(f"✅ {index}/{len(linhas)} perícia coletada - UF: '{uf}', Município: '{municipio}'")

                except Exception as e:
                    print(f"⚠️ Erro ao processar item {index}: {e}")
                    logger.exception(f"Erro detalhado ao processar item {index}")

                finally:
                    # Fecha o modal com segurança
                    try:
                        close_btn = self.driver.find_element(By.CSS_SELECTOR, 'i[ng-click*="fecharModal"]')
                        self.driver.execute_script("arguments[0].click();", close_btn)
                        wait.until(
                            EC.invisibility_of_element_located(
                                (By.CSS_SELECTOR, 'div[uib-modal-window="modal-window"]')
                            )
                        )
                        print("🔒 Modal fechado e DOM liberado")
                    except Exception as e:
                        print(f"⚠️ Erro ao fechar modal corretamente: {e}")

        # --- Loop de páginas ---
        pagina_atual = 1
        max_tentativas_proxima_pagina = 3

        while True:
            print(f"\n📄 Coletando página {pagina_atual}...")
            extrair_pericias_da_pagina()

            # Verifica se existe próxima página
            tem_proxima_pagina = False

            try:
                btn_proxima = self.driver.find_element(By.CSS_SELECTOR, "li.pagination-next a")
                parent_li = btn_proxima.find_element(By.XPATH, "..")

                classes = parent_li.get_attribute("class") or ""
                if "disabled" in classes:
                    print("✅ Última página alcançada (botão desabilitado)")
                    break

                tem_proxima_pagina = True

            except NoSuchElementException:
                print("✅ Última página alcançada (botão não encontrado)")
                break

            # Tenta ir para a próxima página
            if tem_proxima_pagina:
                tentativa = 0
                sucesso = False

                while tentativa < max_tentativas_proxima_pagina and not sucesso:
                    try:
                        tentativa += 1
                        print(f"🔄 Tentativa {tentativa} de ir para página {pagina_atual + 1}...")

                        self.driver.execute_script("arguments[0].scrollIntoView(true);", btn_proxima)
                        time.sleep(0.5)

                        try:
                            tbody_antes = self.driver.find_element(
                                By.CSS_SELECTOR, "table.insp360-grid-primeira-tabela tbody"
                            )
                            primeira_linha_antes = tbody_antes.find_element(By.TAG_NAME, "tr")
                            texto_primeira_linha_antes = primeira_linha_antes.text
                        except:
                            texto_primeira_linha_antes = None

                        self.driver.execute_script("arguments[0].click();", btn_proxima)
                        print("🖱️ Clique executado, aguardando carregamento...")

                        time.sleep(2)

                        try:
                            tbody_depois = WebDriverWait(self.driver, 8).until(
                                EC.presence_of_element_located(
                                    (By.CSS_SELECTOR, "table.insp360-grid-primeira-tabela tbody")
                                )
                            )

                            WebDriverWait(self.driver, 5).until(
                                lambda d: len(d.find_elements(
                                    By.CSS_SELECTOR, "table.insp360-grid-primeira-tabela tbody tr"
                                )) > 0
                            )

                            primeira_linha_depois = tbody_depois.find_element(By.TAG_NAME, "tr")
                            texto_primeira_linha_depois = primeira_linha_depois.text

                            if texto_primeira_linha_antes and texto_primeira_linha_depois == texto_primeira_linha_antes:
                                print(f"⚠️ Conteúdo da tabela não mudou (tentativa {tentativa})")
                                time.sleep(1)
                                continue

                            pagina_atual += 1
                            print(f"✅ Navegou para página {pagina_atual}")
                            sucesso = True

                        except TimeoutException:
                            print(f"⚠️ Timeout ao aguardar atualização da tabela (tentativa {tentativa})")
                            time.sleep(1)

                    except Exception as e:
                        print(f"⚠️ Erro na tentativa {tentativa}: {str(e)[:100]}")
                        time.sleep(1)

                if not sucesso:
                    print(
                        f"❌ Não foi possível avançar para a próxima página após {max_tentativas_proxima_pagina} tentativas")
                    break

        print(f"\n🧾 Total de perícias coletadas: {len(pericia_lista)}")
        return pericia_lista
