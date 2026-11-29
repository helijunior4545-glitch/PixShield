# PixShield

**Antes de pagar, entenda o risco.**

PixShield é um laboratório de segurança Pix para o **Hack Brasil 2026 — Cibersegurança**. Analisa o formato TLV/EMV de um Pix Copia e Cola, valida o CRC16 e explica os sinais de risco técnico.

**Limite essencial:** CRC válido não prova que o recebedor seja legítimo. Os escores descrevem anomalias estruturais, não probabilidades de fraude. O protótipo não executa pagamentos nem consulta bases bancárias.

## Rodar localmente

Requer Python 3.11+.

```bash
git clone https://github.com/helijunior4545-glitch/PixShield.git
cd PixShield
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py test
python manage.py runserver
```

Abra http://127.0.0.1:8000 e use **Carregar exemplo sintético**.

## API

`POST /api/analyze/` com `{"payload":"000201..."}`, retornando `status`, `score`, `findings`, `details` e `disclaimer`. O servidor não persiste o conteúdo recebido.

## Componentes

- `pixshield/parser.py`: leitura TLV por comprimento em bytes e CRC16/CCITT-FALSE.
- `pixshield/analyzer.py`: regras auditáveis e alertas.
- `pixshield/views.py`: interface e API.
- `pixshield/tests.py`: testes automatizados.
- `Dockerfile`: deploy com Gunicorn e WhiteNoise.

## Deploy

Para produção, defina `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY` (forte), `DJANGO_ALLOWED_HOSTS` e `DJANGO_CSRF_TRUSTED_ORIGINS` com sua origem HTTPS. Configure HTTPS no proxy e inicie o container na porta 8000.

## Checklist

- [x] Repositório público
- [x] Código do MVP, testes e Dockerfile
- [ ] Testes confirmados no CI
- [ ] Demo hospedada
- [ ] Vídeo demonstrativo de até 3 minutos
- [ ] Submissão ao Hack Brasil

## Licença

MIT.

## V30 operational release candidate

See [release gates and deployment runbook](docs/release-v30.md), [operations](docs/operations.md) and [recovery](docs/recovery.md). Release status depends on the full CI result; this is not production certification.

## V31 — Financial investigation intelligence

PixShield is evolving toward faster, impartial commercial transaction investigations without reducing security or interfering with payment settlement. See [transaction evidence foundation](docs/transaction-evidence.md). Evidence assertions are not proof of legitimacy; institutional decisions remain independent.
