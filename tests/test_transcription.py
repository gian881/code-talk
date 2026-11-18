# Testa a medida de pausa da transcrição, sem carregar o Whisper.

from prova_do_meu_codigo.transcription import Transcript


def test_longest_pause_is_the_biggest_gap() -> None:
    transcript = Transcript(
        text="a b c", segments=[(0.0, 3.1), (15.2, 19.8), (20.0, 21.0)]
    )
    assert round(transcript.longest_pause, 1) == 12.1


def test_one_segment_has_no_pause() -> None:
    assert Transcript(text="a", segments=[(0.0, 2.0)]).longest_pause == 0.0
