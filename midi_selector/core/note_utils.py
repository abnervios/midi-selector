NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def note_to_name(note: int) -> str:
    if not 0 <= note <= 127:
        return '???'
    octave = (note // 12) - 1
    return f"{NOTE_NAMES[note % 12]}{octave}"
