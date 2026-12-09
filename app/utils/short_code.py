'''Short-code generation, the Python equivalent of nanoid(7).

nanoid's default alphabet is 64 URL-safe characters, so seven of them give the
same 64**7 keyspace the Node app had.
'''

import secrets

ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-'
CODE_LENGTH = 7


def generate_short_code(length: int = CODE_LENGTH) -> str:
    return ''.join(secrets.choice(ALPHABET) for _ in range(length))
