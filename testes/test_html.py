from gerar import gerar


def test_pagina_mostra_nome_e_cargo(tmp_path):
    html = gerar(tmp_path / "site").read_text(encoding="utf-8")
    assert "<h1>Matheus Belmonte</h1>" in html
    assert "Analista de BI sênior" in html
