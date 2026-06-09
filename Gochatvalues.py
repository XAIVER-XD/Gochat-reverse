import os
import json
import uuid
import time
import random
import hashlib
import base64
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

class GoChatPayloadGenerator:
    def __init__(self, phone_passphrase: str, session_key: str, session_iv: str):
        self.phone_passphrase = phone_passphrase
        self.session_key = session_key
        self.session_iv = session_iv
        self.phone_iv_bytes = b"ddc0f15cc2c90fca"
        self.phone_key_bytes = self._derive_cryptlib_key(self.phone_passphrase)
        self.session_key_bytes = self._derive_cryptlib_key(self.session_key)
        self.session_iv_bytes = self._prepare_iv_bytes(self.session_iv)

    def _derive_cryptlib_key(self, passphrase: str) -> bytes:
        sha256_hash = hashlib.sha256(passphrase.encode('utf-8')).hexdigest()
        key_str = sha256_hash[:32].lower()
        
        final_key = bytearray(32)
        k_bytes = key_str.encode('utf-8')
        final_key[:min(len(k_bytes), 32)] = k_bytes[:min(len(k_bytes), 32)]
        return bytes(final_key)

    def _prepare_iv_bytes(self, iv_str: str) -> bytes:
        i_bytes = iv_str.encode('utf-8')
        final_iv = bytearray(16)
        final_iv[:min(len(i_bytes), 16)] = i_bytes[:min(len(i_bytes), 16)]
        return bytes(final_iv)

    def aes_encrypt(self, plaintext: str, key: bytes, iv: bytes) -> str:
        cipher = AES.new(key, AES.MODE_CBC, iv)
        padded_data = pad(plaintext.encode('utf-8'), AES.block_size, style='pkcs7')
        return base64.b64encode(cipher.encrypt(padded_data)).decode('utf-8')

    def generate_signature_salt(self) -> str:
        pool = list("0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!@#$%?^&*")
        random.shuffle(pool)
        return "".join(pool[:16])

    def generate_push_token(self) -> str:
        return os.urandom(32).hex()

    def build_payload(self, target_phone: str) -> dict:
        encrypted_phone = self.aes_encrypt(target_phone, self.phone_key_bytes, self.phone_iv_bytes)
        raw_device_id = f"device-node-{uuid.uuid4()}"[:20]
        encrypted_device_id = self.aes_encrypt(raw_device_id, self.phone_key_bytes, self.phone_iv_bytes)
        timestamp_ms = int(time.time() * 1000)
        salt = self.generate_signature_salt()
        plain_signature_text = f"{timestamp_ms}_android_init-reg_{salt}"
        calculated_signature = self.aes_encrypt(plain_signature_text, self.session_key_bytes, self.session_iv_bytes)

        return {
            "action": "reg",
            "mobile_number": encrypted_phone,
            "lang": "en",
            "device_id": encrypted_device_id,
            "device_token": self.generate_push_token(),
            "signature": calculated_signature,
            "device_token_VOIP": self.generate_push_token()
        }


PHONE_PASSPHRASE = "n2GewPFlRY6QdhqBFCTt64"
SESSION_KEY      = "6wqpnEQKVSwFJaJ5z4fk97"
SESSION_IV       = "LmRzKZWyYDGqpaH9"

TARGET_PHONE     = "201005633831"
generator = GoChatPayloadGenerator(
    phone_passphrase=PHONE_PASSPHRASE, 
    session_key=SESSION_KEY, 
    session_iv=SESSION_IV
)

dynamic_payload = generator.build_payload(TARGET_PHONE)
print(json.dumps(dynamic_payload, indent=2))

