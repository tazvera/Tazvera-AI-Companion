"""A balance question is answered from the wallet, not from imagination."""

from fastapi.testclient import TestClient

from config import Settings
from main import create_app
from wallet_context import asks_about_balance, context_line
from wallet_read import WalletSnapshot


def test_only_balance_questions_ask_the_wallet():
    assert asks_about_balance("माझं बॅलन्स किती आहे?")
    assert asks_about_balance("mera balance kitna hai")
    assert asks_about_balance("what is my balance")
    assert not asks_about_balance("नमस्कार, कसं आहेस?")
    assert not asks_about_balance("ट्रांझॅक्शनची फी किती?")


def test_the_line_says_read_only():
    line = context_line(
        WalletSnapshot(address="0xabc", balance="12.5", symbol="TZV", source="x", net="bnb")
    )

    assert "12.5 TZV" in line
    assert "bnb" in line
    assert "read-only" in line


def test_the_balance_reaches_the_model_when_asked(monkeypatch, tmp_path):
    import main as main_module
    import wallet_context

    class Provider:
        name = "recorder"

        def __init__(self):
            self.contexts = []

        def generate(self, message, language, context=""):
            self.contexts.append(context)
            return "उत्तर"

    monkeypatch.setattr(
        main_module,
        "read_balance",
        lambda base, address, net="shardeum", timeout=8.0: WalletSnapshot(
            address=address, balance="7.5", symbol="BNB", source=base, net=net
        ),
    )

    provider = Provider()
    client = TestClient(
        create_app(
            Settings(
                knowledge_path=str(tmp_path / "k.json"),
                ecosystem_seed=False,
                wallet_read_url="https://wallet.example/api/wallet-balance",
                wallet_address="0xabc",
                wallet_net="bnb",
            ),
            provider=provider,
        )
    )

    client.post("/chat", json={"message": "माझं बॅलन्स किती आहे?"})

    assert any("7.5 BNB" in context for context in provider.contexts)
