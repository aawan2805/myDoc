from app.processing.chunking import CHUNK_SIZE_CHARS, split_into_chunks


def test_texto_vacio_no_da_chunks():
    assert split_into_chunks("   \n\n  ") == []


def test_parrafos_pequenos_van_juntos_en_el_cubo():
    text = "Artículo 5\n\nEl titular podrá renovar el documento.\n\nArtículo 6"
    assert split_into_chunks(text) == [text]


def test_cubo_lleno_se_cierra_y_empieza_otro():
    a = "a" * 1000
    b = "b" * 1000
    assert split_into_chunks(f"{a}\n\n{b}") == [a, b]


def test_parrafo_enorme_se_corta_en_frases():
    sentence = "Mi DNI caduca el 15/03/2030. "
    chunks = split_into_chunks(sentence * 200)
    assert len(chunks) > 1
    assert all(len(c) <= CHUNK_SIZE_CHARS for c in chunks)
    assert all(c.endswith("2030.") for c in chunks)  # ninguna frase partida


def test_palabra_gigante_sin_espacios_no_se_cuelga():
    chunks = split_into_chunks("x" * 5000)
    assert "".join(chunks) == "x" * 5000


def test_no_se_pierde_texto():
    text = "Titular del contrato:\n\n" + "Una frase cualquiera. " * 300 + "\n\nFin."
    joined = " ".join(split_into_chunks(text)).split()
    assert joined == text.split()


def test_es_determinista():
    text = "Hola. " * 500
    assert split_into_chunks(text) == split_into_chunks(text)
