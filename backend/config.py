import os
PORT=int(os.getenv('PORT','8080'))
DATABASE_URL=os.getenv('DATABASE_URL','sqlite:///./valetlite.db')
STORAGE_DIR=os.getenv('STORAGE_DIR','./storage/videos')
RETENTION_DAYS=int(os.getenv('RETENTION_DAYS','30'))
CAPTURE_CODE_TTL_MIN=int(os.getenv('CAPTURE_CODE_TTL_MIN','10'))
MAX_UPLOAD_MB=int(os.getenv('MAX_UPLOAD_MB','10'))
TIMEZONE=os.getenv('TIMEZONE','Asia/Makassar')
