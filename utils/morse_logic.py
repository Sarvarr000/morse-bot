# Lotinni Morsega va Aksincha uchun lug'at
MORSE_CODE_DICT = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..',
    '0': '-----', '1': '.----', '2': '..---', '3': '...--', '4': '....-',
    '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.',
    ' ': '/', '.': '.-.-.-', ',': '--..--', '?': '..--..', '!': '-.-.--',
    ':': '---...', ';': '-.-.-.', '(': '-.--.', ')': '-.--.-', '&': '.-...',
    '=': '-...-', '+': '.-.-.', '-': '-....-', '_': '..--.-', '"': '.-..-.',
    '$': '...-..-', '@': '.--.-.'
}

REVERSE_MORSE_CODE_DICT = {value: key for key, value in MORSE_CODE_DICT.items()}

def text_to_morse(text: str) -> str:
    """Lotin matnni Morse kodiga o'zgartiradi."""
    text = text.upper()
    morse = ' '.join(MORSE_CODE_DICT.get(char, '') for char in text)
    return morse

def morse_to_text(morse: str) -> str:
    """Morse kodini Lotin matnga o'zgartiradi."""
    morse_list = morse.upper().split(' ')
    text = ''.join(REVERSE_MORSE_CODE_DICT.get(code, '█') for code in morse_list if code)
    return text.replace('█', '❓')