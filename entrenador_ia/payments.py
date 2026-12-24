import mercadopago
from fastapi import APIRouter, Request
from pydantic import BaseModel
from database import actualizar_a_pro, obtener_o_crear_usuario

router = APIRouter()

# 1. Pega aquí tu Access Token de Mercado Pago (lo sacas en mercadopago.com.pe/developers)
# Usa el de PRUEBA (TEST-...) mientras desarrollas y el de PRODUCCIÓN (APP_USR-...) al lanzar
MP_ACCESS_TOKEN = "TU_ACCESS_TOKEN_DE_MERCADO_PAGO"
sdk = mercadopago.SDK(MP_ACCESS_TOKEN)

class SolicitudPago(BaseModel):
    email: str

# 2. Ruta para generar el link de pago de S/ 19 (Checkout Pro: Tarjetas + Yape)
@router.post("/crear-pago")
async def crear_preferencia_pago(datos: SolicitudPago):
    # Aseguramos que el usuario exista en SQLite antes de cobrarle
    obtener_o_crear_usuario(datos.email)

    # Cambia esta URL por tu dominio real cuando subas tu web a internet
    url_base = "http://127.0.0.1:8000"

    preference_data = {
        "items": [
            {
                "title": "Plan PRO - Simulador de Entrevistas IA (5 sesiones)",
                "quantity": 1,
                "unit_price": 19.00,
                "currency_id": "PEN"  # Soles peruanos
            }
        ],
        "payer": {
            "email": datos.email
        },
        # Guardamos el correo del comprador como referencia para saber a quién activar el PRO
        "external_reference": datos.email,
        "back_urls": {
            "success": f"{url_base}/?pago=exitoso&email={datos.email}",
            "failure": f"{url_base}/?pago=fallido",
            "pending": f"{url_base}/?pago=pendiente"
        },
        "auto_return": "approved",
        # Cuando subas tu web a internet (con HTTPS), activa esta línea para el Webhook automático:
        # "notification_url": f"{url_base}/webhook-mercadopago"
    }

    preference_response = sdk.preference().create(preference_data)
    preferencia = preference_response["response"]

    # Devuelve el enlace oficial de Mercado Pago (init_point)
    return {
        "checkout_url": preferencia["init_point"],
        "sandbox_url": preferencia.get("sandbox_init_point")
    }

# 3. Webhook: Mercado Pago avisa aquí automáticamente apenas se aprueba el Yape o tarjeta
@router.post("/webhook-mercadopago")
async def recibir_notificacion_pago(request: Request):
    params = request.query_params
    topic = params.get("topic") or params.get("type")
    payment_id = params.get("id") or params.get("data.id")

    if topic == "payment" and payment_id:
        # Consultamos a Mercado Pago el estado real de ese pago
        payment_info = sdk.payment().get(payment_id)
        pago = payment_info["response"]

        if pago.get("status") == "approved":
            email_usuario = pago.get("external_reference")
            if email_usuario:
                # Actualizamos SQLite: pasa a PRO y recibe +5 entrevistas
                actualizar_a_pro(email=email_usuario, creditos_extra=5)
                print(f"✅ PAGO APROBADO: Usuario {email_usuario} actualizado a PRO.")

    return {"status": "ok"}