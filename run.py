import os
from app import create_app

default_environment = "production" if os.environ.get("VERCEL") else "development"
app = create_app(os.environ.get("FLASK_ENV", default_environment))

if __name__ == "__main__":
    app.run(
        host=os.environ.get("FLASK_HOST", "127.0.0.1"),
        port=int(os.environ.get("FLASK_PORT", 5000)),
        debug=app.config.get("DEBUG", True),
    )
