# Solidariedade Verde — MVP de Triagem por CPF e Estoque FEFO

Sistema web *mobile-first* desenvolvido para o **Instituto Solidariedade Verde** (Zona Sul de São Paulo), alinhado ao **ODS 2 (Fome Zero e Agricultura Sustentável — Meta 2.1)**.

## Objetivo do MVP
Eliminar filas lentas baseadas em fichas de papel, impedir entregas duplicadas de cestas básicas no mesmo ciclo mensal por meio de validação única por CPF e evitar o desperdício de alimentos perecíveis utilizando ordenação e baixa automática **FEFO** (*First-Expired, First-Out*).

## Arquitetura e Tecnologias
- **Padrão Arquitetural:** Django MVT (*Model-View-Template*) com Camada de Serviços (`triagem/services.py`) para isolamento das regras de negócio e transações atômicas.
- **Backend:** Python 3.12 + Django 5.1 LTS
- **Frontend:** HTML5 Semântico + Bootstrap 5 (WCAG 2.1 AA, contraste >= 4,5:1, áreas de toque >= 48px e redundância visual por cor, ícone e texto).
- **Banco de Dados:** SQLite 3 (desenvolvimento/testes) e PostgreSQL 16 (produção).
- **Qualidade e CI:** `pytest`, `pytest-django`, `pytest-cov` e GitHub Actions (`.github/workflows/ci.yml`).

## Como Executar Localmente

```bash
# 1. Crie e ative o ambiente virtual
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Execute as migrações e popule os dados de demonstração
python manage.py migrate
python manage.py seed_demo

# 4. Inicie o servidor de desenvolvimento
python manage.py runserver
```

### Credenciais Fictícias de Demonstração (`seed_demo`)
- **Coordenação:** usuário `mariana.almeida` | senha `Teste@2026`
- **Voluntário:** usuário `carlos.mendes` | senha `Teste@2026`

## Executando Testes Automatizados

```bash
pytest --cov=triagem
```
