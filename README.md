🏠 Web Scraping Imobiliário com Resolução de Captcha (Amazon WAF) Este projeto automatiza a extração de dados de propriedades do site Redfin, utilizando técnicas avançadas para contornar proteções de bot e resolver desafios de captcha de forma programática.

🚀 Motivação No setor de Investimentos, o acesso a dados imobiliários atualizados é crucial para análises de mercado. Este script supera bloqueios complexos (Amazon WAF) que impedem ferramentas de raspagem comuns, garantindo a coleta contínua de preços e informações.

🛠️ Tecnologias Python 3.x

Selenium: Automação de navegação simulando comportamento humano.

API Anti-Captcha: Integração para resolução automatizada de desafios Amazon WAF/gokuProps.

Pandas & Openpyxl: Estruturação e formatação de dados diretamente em Excel.

📊 Diferenciais Técnicos Bypass de Detecção: Configurações de User-Agent e desativação de flags de automação para evitar bloqueios.

Extração Dinâmica (gokuProps): Lógica para identificar parâmetros de segurança ocultos no código-fonte da página.

Formatação de Dados: O script não apenas extrai, mas formata colunas de data e valores no Excel para uso imediato em relatórios financeiros.

🔒 Segurança As chaves de API e caminhos de arquivos devem ser gerenciados via variáveis de ambiente (.env) para garantir que credenciais sensíveis não sejam expostas.

⚙️ Configuração Automática Para rodar o scraper de forma automática, o script busca a URL do imóvel e a chave da API através de variáveis de ambiente.

Copie o arquivo .env.example para um novo arquivo chamado .env.

Substitua o campo REDFIN_TARGET_URL pelo link do imóvel que você deseja monitorar.

O script lerá estas informações sem a necessidade de interação manual via teclado.

---

🏠 Real Estate Web Scraping with Captcha Resolution (Amazon WAF) This project automates property data extraction from Redfin, utilizing advanced techniques to bypass bot protections and solve captcha challenges programmatically.

🚀 Motivation In the Investment sector, access to up-to-date real estate data is crucial for market analysis. This script overcomes complex blocks (Amazon WAF) that hinder common scraping tools, ensuring continuous collection of prices and property information.

🛠️ Technologies Python 3.x

Selenium: Browser automation simulating human behavior.

Anti-Captcha API: Integration for automated solving of Amazon WAF/gokuProps challenges.

Pandas & Openpyxl: Data structuring and formatting directly into Excel.

📊 Technical Highlights Detection Bypass: User-Agent configurations and automation flag deactivation to prevent blocks.

Dynamic Extraction (gokuProps): Logic to identify hidden security parameters in the page's source code.

Data Formatting: The script not only extracts but also formats date and value columns in Excel for immediate use in financial reports.

🔒 Security API keys and file paths must be managed via environment variables (.env) to ensure sensitive credentials are not exposed.

⚙️ Automatic Configuration To run the scraper automatically, the script retrieves the property URL and API key through environment variables.

Copy the .env.example file to a new file named .env.

Replace the REDFIN_TARGET_URL field with the property link you wish to monitor.

The script will process this information without the need for manual keyboard interaction.