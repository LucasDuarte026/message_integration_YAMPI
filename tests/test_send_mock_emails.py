import os
import pytest

from scripts import send_mock_emails


def test_template_specs_cover_all_9_templates():
    """Garante cobertura dos 9 templates oficiais (6 pedidos + 3 carrinhos)."""
    names = [spec.name for spec in send_mock_emails.TEMPLATE_SPECS]
    assert names == [
        "pedido_aprovado",
        "pedido_pendente",
        "pedido_a_caminho",
        "cupom_pedido_1",
        "cupom_pedido_2",
        "cupom_pedido_3",
        "carrinho_abandonado_cupom4",
        "carrinho_abandonado_cupom5",
        "carrinho_abandonado_cupom6",
    ]


def test_select_templates_rejects_unknown_name():
    """Garante falha explícita ao solicitar template inexistente."""
    with pytest.raises(ValueError, match="Templates desconhecidos"):
        send_mock_emails.select_templates(["template_inexistente"])


def test_run_mock_dispatch_dry_run_all_9_templates(monkeypatch):
    """Executa todos os 9 templates em dry-run verificando ENVIRONMENT=development e retorno True."""
    captured_envs = []

    def fake_setup_logging(verbose=False):
        captured_envs.append(os.environ.get("ENVIRONMENT"))

    monkeypatch.setattr(send_mock_emails, "setup_logging", fake_setup_logging)
    monkeypatch.setattr(send_mock_emails, "flush_telemetry", lambda: None)

    results = send_mock_emails.run_mock_dispatch(
        recipient_email="mock@exemplo.com",
        send_real=False,
        sentry_env="development",
    )

    assert captured_envs == ["development"]
    assert len(results) == 9
    assert all(ok for _, ok in results)


def test_run_mock_dispatch_filters_specific_templates(monkeypatch):
    """Permite filtrar subconjunto de templates via --templates."""
    monkeypatch.setattr(send_mock_emails, "setup_logging", lambda verbose=False: None)
    monkeypatch.setattr(send_mock_emails, "flush_telemetry", lambda: None)

    results = send_mock_emails.run_mock_dispatch(
        recipient_email="mock@exemplo.com",
        send_real=False,
        template_names=["pedido_aprovado", "carrinho_abandonado_cupom6"],
    )

    assert results == [
        ("pedido_aprovado", True),
        ("carrinho_abandonado_cupom6", True),
    ]


def test_build_runtime_config_fallbacks_missing_assets_dir(monkeypatch):
    """Faz fallback para src/templates/emails/assets/images quando EMAIL_ASSETS_DIR do .env não existe no host."""
    monkeypatch.setenv("EMAIL_ASSETS_DIR", "/app/email_assets_inexistente")
    config = send_mock_emails.build_runtime_config("mock@exemplo.com")
    assert os.path.isdir(config.EMAIL_ASSETS_DIR)
    assert config.EMAIL_ASSETS_DIR.endswith("src/templates/emails/assets/images")


def test_parse_args_uses_mock_email_recipient_env(monkeypatch):
    """Usa MOCK_EMAIL_RECIPIENT do ambiente como destinatário padrão quando --to é omitido."""
    monkeypatch.setenv("MOCK_EMAIL_RECIPIENT", "env_mock@exemplo.com")
    args = send_mock_emails.parse_args([])
    assert args.to == "env_mock@exemplo.com"


def test_run_mock_dispatch_send_real_rejects_placeholder_recipient(monkeypatch):
    """Impede disparo SMTP real se o destinatário ainda for o placeholder padrão."""
    monkeypatch.delenv("MOCK_EMAIL_RECIPIENT", raising=False)
    monkeypatch.delenv("TEST_EMAIL_RECIPIENT", raising=False)
    with pytest.raises(ValueError, match="MOCK_EMAIL_RECIPIENT"):
        send_mock_emails.run_mock_dispatch(
            recipient_email=send_mock_emails.DEFAULT_RECIPIENT_PLACEHOLDER,
            send_real=True,
        )
