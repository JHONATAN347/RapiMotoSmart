# RapiMoto Smart - versión final

## Ejecutar localmente
1. Inicia Apache y MySQL en XAMPP.
2. Crea/importa la base `rapimoto` usando `database/rapimoto.sql`.
3. Copia `.env.example` como `.env` y completa las variables.
4. Instala dependencias: `pip install -r requirements.txt`.
5. Ejecuta: `python app.py`.
6. Abre `http://127.0.0.1:5000`.

## Producción
La aplicación lee `PORT` y `0.0.0.0`, y puede servirse con Gunicorn usando `gunicorn app:app`. Las credenciales se configuran como variables de entorno.

## Importante
No subas `.env` al repositorio. Usa `.env.example` como plantilla.

## Recuperación de contraseña
Para SMTP se requieren `MAIL_USERNAME` y `MAIL_PASSWORD`. En Render, el servicio gratuito bloquea SMTP en los puertos 25/465/587, por lo que para mantener recuperación por SMTP se necesita un plan/servicio que permita SMTP o cambiar el envío a una API HTTP de correo.
