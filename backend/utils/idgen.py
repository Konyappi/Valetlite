import uuid, random

def new_id():
    return uuid.uuid4().hex

def new_capture_code():
    return ''.join(str(random.randint(0,9)) for _ in range(6))
