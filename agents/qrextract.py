from pyzbar.pyzbar import decode
from PIL import Image


class QRExtractionAgent:

    @staticmethod
    def extract(qr_path):
        with Image.open(qr_path) as image:
            decoded = decode(image)

        if not decoded:
            return None

        return decoded[0].data.decode("utf-8")
