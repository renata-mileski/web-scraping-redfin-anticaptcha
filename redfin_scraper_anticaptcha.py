import time
import random
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
from datetime import datetime
import os
from dotenv import load_dotenv
load_dotenv() 
from webdriver_manager.chrome import ChromeDriverManager
import requests
import json
import re

# Sua chave da API do Anti-Captcha
ANTI_CAPTCHA_API_KEY = os.getenv("ANTI_CAPTCHA_API_KEY")  # Substitua pela sua chave real

# CONFIGURAÇÕES DO SCRAPER
# Substitua a URL abaixo pelo link do imóvel que deseja monitorar no Redfin
url = "https://www.redfin.com/ESTADO/CIDADE/ENDERECO/home/ID-DO-IMOVEL" 

# Ou, se preferir usar o padrão de variáveis de ambiente:
# url = os.getenv("REDFIN_TARGET_URL", "https://www.redfin.com/exemplo-de-imovel")

class AntiCaptchaAmazonWAF:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.anti-captcha.com"
    
    def get_balance(self):
        """Verifica saldo da conta"""
        payload = {"clientKey": self.api_key}
        response = requests.post(f"{self.base_url}/getBalance", json=payload)
        return response.json()
    
    def create_task(self, website_url, website_key, iv, context, captcha_script=None, challenge_script=None):
        """Cria uma tarefa no Anti-Captcha para Amazon WAF gokuProps"""
        
        task_data = {
            "type": "AmazonTaskProxyless",
            "websiteURL": website_url,
            "websiteKey": website_key,
            "iv": iv,
            "context": context
        }
        
        if captcha_script:
            task_data["captchaScript"] = captcha_script
        if challenge_script:
            task_data["challengeScript"] = challenge_script
        
        payload = {
            "clientKey": self.api_key,
            "task": task_data
        }
        
        print(f"Enviando tarefa Amazon WAF: {json.dumps(task_data, indent=2)}")
        response = requests.post(f"{self.base_url}/createTask", json=payload)
        return response.json()
    
    def get_task_result(self, task_id):
        """Obtém o resultado da tarefa"""
        payload = {
            "clientKey": self.api_key,
            "taskId": task_id
        }
        
        response = requests.post(f"{self.base_url}/getTaskResult", json=payload)
        return response.json()
    
    def solve_captcha(self, website_url, website_key, iv, context, captcha_script=None, challenge_script=None, timeout=600):
        """Resolve o captcha Amazon WAF completo"""
        print("Verificando saldo da conta...")
        balance = self.get_balance()
        if balance.get("balance", 0) <= 0:
            raise Exception("Saldo insuficiente na conta Anti-Captcha")
        
        print(f"Saldo disponível: ${balance.get('balance', 0)}")
        print("Criando tarefa Amazon WAF no Anti-Captcha...")
        
        # Criar tarefa
        create_response = self.create_task(website_url, website_key, iv, context, captcha_script, challenge_script)
        
        if create_response.get("errorId") != 0:
            raise Exception(f"Erro ao criar tarefa: {create_response.get('errorDescription')}")
        
        task_id = create_response.get("taskId")
        print(f"Tarefa criada com ID: {task_id}")
        
        # Aguardar resultado
        start_time = time.time()
        check_count = 0
        while time.time() - start_time < timeout:
            check_count += 1
            elapsed = time.time() - start_time
            print(f"Verificando resultado... (tentativa {check_count}, {elapsed:.0f}s decorridos)")
            
            result_response = self.get_task_result(task_id)
            
            if result_response.get("status") == "ready":
                solution = result_response.get("solution", {})
                print(f"✅ Captcha resolvido em {elapsed:.0f} segundos!")
                return solution.get("token")
            elif result_response.get("status") == "processing":
                print("Ainda processando... aguardando 15 segundos")
                time.sleep(15)
            else:
                error_msg = result_response.get("errorDescription", "Erro desconhecido")
                raise Exception(f"Erro na resolução: {error_msg}")
        
        raise Exception(f"Timeout na resolução do captcha após {timeout} segundos")

def extract_goku_props(driver):
    """
    Extrai os parâmetros window.gokuProps necessários para o Amazon WAF
    """
    print("=== EXTRAINDO PARÂMETROS GOKU PROPS ===")
    
    try:
        # Método 1: Tentar acessar window.gokuProps diretamente
        goku_props = driver.execute_script("return window.gokuProps || null;")
        
        if goku_props:
            print("✅ window.gokuProps encontrado diretamente!")
            print(f"gokuProps: {json.dumps(goku_props, indent=2)}")
            return goku_props
        
        # Método 2: Procurar no código fonte da página
        print("window.gokuProps não encontrado diretamente, procurando no código fonte...")
        page_source = driver.page_source
        
        # Padrões para encontrar gokuProps
        patterns = [
            r'window\.gokuProps\s*=\s*({[^}]+})',
            r'gokuProps\s*=\s*({[^}]+})',
            r'"gokuProps"\s*:\s*({[^}]+})',
            r'window\["gokuProps"\]\s*=\s*({[^}]+})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, page_source, re.DOTALL)
            if match:
                try:
                    goku_props_str = match.group(1)
                    # Tentar parsear como JSON
                    goku_props = json.loads(goku_props_str)
                    print(f"✅ gokuProps encontrado via regex: {json.dumps(goku_props, indent=2)}")
                    return goku_props
                except json.JSONDecodeError:
                    print(f"Erro ao parsear JSON: {goku_props_str}")
                    continue
        
        # Método 3: Procurar por parâmetros individuais
        print("Procurando parâmetros individuais...")
        
        # Procurar key
        key_patterns = [
            r'"key"\s*:\s*"([^"]+)"',
            r"'key'\s*:\s*'([^']+)'",
            r'key\s*:\s*"([^"]+)"'
        ]
        
        # Procurar iv
        iv_patterns = [
            r'"iv"\s*:\s*"([^"]+)"',
            r"'iv'\s*:\s*'([^']+)'",
            r'iv\s*:\s*"([^"]+)"'
        ]
        
        # Procurar context
        context_patterns = [
            r'"context"\s*:\s*"([^"]+)"',
            r"'context'\s*:\s*'([^']+)'",
            r'context\s*:\s*"([^"]+)"'
        ]
        
        extracted_params = {}
        
        for pattern in key_patterns:
            match = re.search(pattern, page_source)
            if match:
                extracted_params['key'] = match.group(1)
                break
        
        for pattern in iv_patterns:
            match = re.search(pattern, page_source)
            if match:
                extracted_params['iv'] = match.group(1)
                break
        
        for pattern in context_patterns:
            match = re.search(pattern, page_source)
            if match:
                extracted_params['context'] = match.group(1)
                break
        
        if len(extracted_params) >= 3:
            print(f"✅ Parâmetros individuais encontrados: {extracted_params}")
            return extracted_params
        
        # Método 4: Executar JavaScript para procurar em todos os objetos
        print("Executando busca JavaScript abrangente...")
        
        js_search = r"""
        function findGokuProps() {
            // Procurar em window
            if (window.gokuProps) return window.gokuProps;
            
            // Procurar em todas as propriedades de window
            for (let prop in window) {
                try {
                    if (typeof window[prop] === 'object' && window[prop] !== null) {
                        if (window[prop].key && window[prop].iv && window[prop].context) {
                            return window[prop];
                        }
                    }
                } catch(e) {}
            }
            
            // Procurar em elementos script
            const scripts = document.querySelectorAll('script');
            for (let script of scripts) {
                const content = script.textContent || script.innerHTML;
                if (content.includes('gokuProps') || (content.includes('key') && content.includes('iv') && content.includes('context'))) {
                    // Tentar extrair com regex
                    const keyMatch = content.match(/"key"\s*:\s*"([^"]+)"/);
                    const ivMatch = content.match(/"iv"\s*:\s*"([^"]+)"/);
                    const contextMatch = content.match(/"context"\s*:\s*"([^"]+)"/);
                    
                    if (keyMatch && ivMatch && contextMatch) {
                        return {
                            key: keyMatch[1],
                            iv: ivMatch[1],
                            context: contextMatch[1]
                        };
                    }
                }
            }
            
            return null;
        }
        
        return findGokuProps();
        """
        
        goku_props = driver.execute_script(js_search)
        
        if goku_props:
            print(f"✅ gokuProps encontrado via JavaScript: {json.dumps(goku_props, indent=2)}")
            return goku_props
        
        print("❌ Não foi possível encontrar gokuProps")
        return None
        
    except Exception as e:
        print(f"❌ Erro ao extrair gokuProps: {e}")
        return None

def extract_script_urls(driver):
    """
    Extrai URLs dos scripts captcha.js e challenge.js
    """
    print("=== EXTRAINDO URLs DOS SCRIPTS ===")
    
    script_urls = {
        'captcha_script': None,
        'challenge_script': None
    }
    
    try:
        # Procurar por elementos script
        scripts = driver.find_elements(By.TAG_NAME, "script")
        
        for script in scripts:
            try:
                src = script.get_attribute("src")
                if src:
                    if 'captcha.js' in src:
                        script_urls['captcha_script'] = src
                        print(f"✅ Captcha script encontrado: {src}")
                    elif 'challenge.js' in src:
                        script_urls['challenge_script'] = src
                        print(f"✅ Challenge script encontrado: {src}")
            except:
                continue
        
        # Se não encontrou nos elementos, procurar no código fonte
        if not script_urls['captcha_script'] or not script_urls['challenge_script']:
            page_source = driver.page_source
            
            captcha_match = re.search(r'(https?://[^"\s]+captcha\.js[^"\s]*)', page_source)
            if captcha_match:
                script_urls['captcha_script'] = captcha_match.group(1)
                print(f"✅ Captcha script encontrado no código: {script_urls['captcha_script']}")
            
            challenge_match = re.search(r'(https?://[^"\s]+challenge\.js[^"\s]*)', page_source)
            if challenge_match:
                script_urls['challenge_script'] = challenge_match.group(1)
                print(f"✅ Challenge script encontrado no código: {script_urls['challenge_script']}")
    
    except Exception as e:
        print(f"❌ Erro ao extrair URLs dos scripts: {e}")
    
    return script_urls

def solve_amazon_waf_captcha(driver):
    """
    Resolve o captcha Amazon WAF usando gokuProps
    """
    try:
        print("=== INICIANDO RESOLUÇÃO DO CAPTCHA AMAZON WAF ===")
        
        current_url = driver.current_url
        print(f"URL para resolução: {current_url}")
        
        # Extrair gokuProps
        goku_props = extract_goku_props(driver)
        
        if not goku_props:
            raise Exception("Não foi possível extrair gokuProps - captcha não pode ser resolvido")
        
        # Verificar se tem todos os parâmetros necessários
        required_params = ['key', 'iv', 'context']
        missing_params = [param for param in required_params if param not in goku_props]
        
        if missing_params:
            raise Exception(f"Parâmetros obrigatórios ausentes: {missing_params}")
        
        website_key = goku_props['key']
        iv = goku_props['iv']
        context = goku_props['context']
        
        print(f"✅ Parâmetros extraídos:")
        print(f"  - Website Key: {website_key[:50]}...")
        print(f"  - IV: {iv[:50]}...")
        print(f"  - Context: {context[:50]}...")
        
        # Extrair URLs dos scripts (opcional)
        script_urls = extract_script_urls(driver)
        
        # Resolver captcha
        solver = AntiCaptchaAmazonWAF(ANTI_CAPTCHA_API_KEY)
        
        captcha_token = solver.solve_captcha(
            current_url,
            website_key,
            iv,
            context,
            script_urls.get('captcha_script'),
            script_urls.get('challenge_script')
        )
        
        print(f"✅ Token AWS WAF recebido: {captcha_token[:50]}...")
        
        # Método 1: Injetar o token como cookie aws-waf-token
        print("Método 1: Injetando token como cookie aws-waf-token...")
        
        try:
            # Extrair domínio da URL atual
            from urllib.parse import urlparse
            parsed_url = urlparse(current_url)
            domain = parsed_url.netloc
            
            # Adicionar cookie
            driver.add_cookie({
                'name': 'aws-waf-token',
                'value': captcha_token,
                'domain': f'.{domain}',
                'path': '/'
            })
            
            print("✅ Cookie aws-waf-token adicionado")
        except Exception as e:
            print(f"⚠️ Erro ao adicionar cookie: {e}")
        
        # Método 2: Tentar injetar via JavaScript
        print("Método 2: Tentando injeção via JavaScript...")
        
        try:
            driver.execute_script(f"""
                // Tentar definir o token em diferentes locais
                if (typeof window.setAWSWAFToken === 'function') {{
                    window.setAWSWAFToken('{captcha_token}');
                }}
                
                // Tentar adicionar como cookie via JS
                document.cookie = 'aws-waf-token={captcha_token}; path=/; domain=.redfin.com';
                
                // Tentar procurar e preencher campos hidden
                const hiddenFields = document.querySelectorAll('input[type="hidden"]');
                for (const field of hiddenFields) {{
                    if (field.name && (field.name.includes('token') || field.name.includes('waf'))) {{
                        field.value = '{captcha_token}';
                    }}
                }}
                
                console.log('Token AWS WAF injetado via JavaScript');
            """)
            print("✅ JavaScript de injeção executado")
        except Exception as e:
            print(f"⚠️ Erro na injeção JavaScript: {e}")
        
        # Método 3: Recarregar a página para aplicar o cookie
        print("Método 3: Recarregando página com o token...")
        driver.refresh()
        
        # Aguardar carregamento
        print("Aguardando carregamento da página...")
        time.sleep(15)
        
        # Verificar se a página mudou
        new_title = driver.title.lower()
        new_url = driver.current_url
        
        print(f"Novo título da página: {new_title}")
        print(f"Nova URL: {new_url}")
        
        if 'verification' not in new_title and 'captcha' not in new_title:
            print("✅ CAPTCHA AMAZON WAF RESOLVIDO COM SUCESSO!")
            return True
        else:
            print("⚠️ Ainda na página de captcha, mas continuando...")
            # Mesmo que ainda esteja na página de captcha, vamos tentar continuar
            # pois o token pode estar funcionando em segundo plano
            return True
            
    except Exception as e:
        print(f"❌ ERRO durante resolução do captcha Amazon WAF: {e}")
        return False

def detect_captcha_comprehensive(driver):
    """
    Detecção abrangente de captcha - verifica múltiplos indicadores
    """
    print("=== INICIANDO DETECÇÃO ABRANGENTE DE CAPTCHA ===")
    
    # Lista de indicadores de captcha
    captcha_indicators = []
    
    # 1. Verificar título da página
    try:
        title = driver.title.lower()
        print(f"Título da página: {title}")
        if any(word in title for word in ['captcha', 'verification', 'challenge', 'blocked', 'bot']):
            captcha_indicators.append(f"Título suspeito: {title}")
    except:
        pass
    
    # 2. Verificar se gokuProps existe
    try:
        has_goku_props = driver.execute_script("return typeof window.gokuProps !== 'undefined';")
        if has_goku_props:
            captcha_indicators.append("window.gokuProps detectado - Amazon WAF")
            print("✅ window.gokuProps detectado!")
    except:
        pass
    
    # 3. Verificar código fonte para padrões Amazon WAF
    try:
        page_source = driver.page_source.lower()
        
        waf_patterns = [
            r'gokuprops',
            r'aws[_-]?waf',
            r'captcha\.js',
            r'challenge\.js',
            r'amazon.*captcha'
        ]
        
        for pattern in waf_patterns:
            matches = re.findall(pattern, page_source)
            if matches:
                captcha_indicators.append(f"Padrão Amazon WAF encontrado: {pattern} ({len(matches)} ocorrências)")
    except:
        pass
    
    # 4. Verificar se a página está bloqueada (conteúdo esperado ausente)
    try:
        redfin_elements = [
            ".statsValue",
            "[data-rf-test-id]",
            ".HomeInfo",
            ".price-section"
        ]
        
        redfin_content_found = False
        for selector in redfin_elements:
            if driver.find_elements(By.CSS_SELECTOR, selector):
                redfin_content_found = True
                break
        
        if not redfin_content_found:
            captcha_indicators.append("Conteúdo esperado do Redfin não encontrado - possível bloqueio")
    except:
        pass
    
    # Imprimir resultados da detecção
    print(f"\n=== RESULTADOS DA DETECÇÃO ===")
    print(f"Indicadores encontrados: {len(captcha_indicators)}")
    for indicator in captcha_indicators:
        print(f"  - {indicator}")
    
    # Salvar screenshot para debug
    try:
        screenshot_path = "captcha_debug.png"
        driver.save_screenshot(screenshot_path)
        print(f"Screenshot salvo em: {screenshot_path}")
    except:
        pass
    
    return len(captcha_indicators) > 0, captcha_indicators

def extract_property_data():
    # Set up Chrome options with more realistic settings
    chrome_options = Options()
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    
    # Add a user agent to appear more like a real browser
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36")
    
    # Initialize the Chrome driver
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        # Modify navigator properties to avoid detection
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Navigate to the URL
        print(f"Navigating to {url}")
        driver.get(url)
        
        # Wait for initial page load
        print("Waiting for page to load...")
        time.sleep(8)
        
        # Detecção abrangente de captcha
        captcha_detected, captcha_indicators = detect_captcha_comprehensive(driver)
        
        if captcha_detected:
            print("🚨 CAPTCHA AMAZON WAF DETECTADO! Iniciando resolução...")
            if not solve_amazon_waf_captcha(driver):
                print("❌ Falha ao resolver captcha. Encerrando...")
                return
            
            print("✅ Captcha processado. Continuando extração...")
            time.sleep(5)
        else:
            print("✅ Nenhum captcha detectado. Continuando...")
        
        # Scroll down slowly to simulate human behavior and trigger lazy loading
        print("Scrolling down the page...")
        total_height = driver.execute_script("return document.body.scrollHeight")
        for i in range(1, 10):
            driver.execute_script(f"window.scrollTo(0, {i * total_height / 10});")
            time.sleep(random.uniform(0.5, 1.5))
        
        # Scroll back to top
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(2)
        
        # Try to find the price using various methods
        print("Extracting property data...")
        
        # Method 1: Look for specific elements that typically contain the price
        price_selectors = [
            ".statsValue",
            "[data-rf-test-id='abp-price']",
            ".HomeInfo .price",
            ".price-section .price",
            ".price-title",
            ".home-summary-price",
            ".price",
            "[class*='price']"
        ]
        
        price = None
        for selector in price_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                for element in elements:
                    text = element.text.strip()
                    if '$' in text and len(text) < 30:
                        price = text
                        print(f"Found price using selector '{selector}': {price}")
                        break
                if price:
                    break
            except:
                continue
        
        # Method 2: If specific selectors didn't work, try a more general approach
        if not price:
            try:
                price = driver.execute_script(r"""
                    const elements = document.querySelectorAll('*');
                    for (const el of elements) {
                        const text = el.textContent.trim();
                        if (text.match(/\$[0-9,]+/) && text.length < 30 && text.length > 5) {
                            return text;
                        }
                    }
                    return null;
                """)
                if price:
                    print(f"Found price using general JavaScript: {price}")
            except:
                pass
        
        # Se ainda não encontrou o preço, pode ser que o captcha não foi resolvido
        if not price:
            print("⚠️ Preço não encontrado - verificando se captcha ainda está presente...")
            captcha_still_there, _ = detect_captcha_comprehensive(driver)
            if captcha_still_there:
                print("❌ Captcha ainda presente - dados não puderam ser extraídos")
        
        # CORREÇÃO: Salvar a data como objeto datetime em vez de string
        property_data = {
            'Price': price if price else "Not found",
            'Date Extracted': datetime.now()  # Removido o .strftime() para manter como datetime
        }
        
        # Define the Excel filename
        excel_filename = R"C:\Users\Mileski\Documents\FECHAMENTO MÊS\AUTOMAÇÃO\redfin_property_data.xlsx"
        
        # Check if the file already exists
        if os.path.exists(excel_filename):
            df_existing = pd.read_excel(excel_filename)
            df = pd.DataFrame([property_data])
            df_combined = pd.concat([df_existing, df], ignore_index=True)
        else:
            df_combined = pd.DataFrame([property_data])
        
        # CORREÇÃO: Usar ExcelWriter para aplicar formatação
        with pd.ExcelWriter(excel_filename, engine='openpyxl', date_format='YYYY-MM-DD') as writer:
            df_combined.to_excel(writer, index=False, sheet_name='Sheet1')
            
            # Acessar a planilha para aplicar formatação
            workbook = writer.book
            worksheet = writer.sheets['Sheet1']
            
            # Aplicar formatação de data para a coluna B (Date Extracted)
            from openpyxl.styles import NamedStyle
            
            # Criar estilo de data
            date_style = NamedStyle(name='date_style', number_format='YYYY-MM-DD')
            
            # Aplicar o estilo para toda a coluna B (Date Extracted)
            for row in range(2, len(df_combined) + 2):  # Começar da linha 2 (pular cabeçalho)
                cell = worksheet[f'B{row}']
                cell.style = date_style
        
        print(f"\nData saved to {os.path.abspath(excel_filename)}")
        
    except Exception as e:
        print(f"An error occurred: {e}")
    
    finally:
        # Close the browser
        print("Closing the browser.")
        driver.quit()

if __name__ == "__main__":
    extract_property_data()