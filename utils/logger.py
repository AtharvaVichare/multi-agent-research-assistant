import os
import json
from datetime import datetime


class Logger:

    def __init__(self):

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        self.log_dir = os.path.join("logs", timestamp)

        os.makedirs(self.log_dir, exist_ok=True)


    def save_text(self, filename, content):

        path = os.path.join(self.log_dir, filename)

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)


    def save_json(self, filename, data):

        path = os.path.join(self.log_dir, filename)

        with open(path, "w", encoding="utf-8") as f:

            json.dump(
                data,
                f,
                indent=4,
                ensure_ascii=False
            )


    def info(self):

        print(f"Logs saved to: {self.log_dir}")