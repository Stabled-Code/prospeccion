# Secuencia de LinkedIn (semiautomática)

Claude redacta cada mensaje con los datos de `personalizacion.csv` y el usuario
aprueba cada uno antes de enviarlo. Nunca inventes productos, señales, montos ni
tasas: si un dato no está, sacá la frase que lo usa.

## Mensaje 1

Hola {first_name}, vi que {empresa} importa {productos}. {senal_frase}
Trabajamos con importadores en Bolivia que pagan a proveedores afuera: pagan en
bolivianos y el proveedor recibe dólares por SWIFT.
Te envío nuestra tasa y tú haces la comparación. ¿Te sirve?

## Mensaje 2 (3–4 días después, con números)

{first_name}, un dato concreto: en un pago de USD {monto_tipico_usd} a
{pais_proveedor}, con la tasa de hoy la diferencia fue de Bs {ahorro} contra el banco.
¿Te armo el mismo número con un pago tuyo?

`{ahorro}` = `monto_tipico_usd × (tasa_banco − tasa_hoy)`. Las tasas del día las da
el usuario. Si no hay monto o tasas, no mandes este mensaje.

## Mensaje 3 (5–7 días después, salida)

{first_name}, no te escribo más por acá. Si los pagos a proveedores los ve otra
persona en {empresa}, ¿me decís quién? Y si algún día el banco te demora un pago,
escribime.

# Facilitadores de pagos (tipo `facilitadora de pagos` y afines)

Misma mecánica y mismas reglas; cambia el ángulo: no importan ellos, mueven los
pagos de sus clientes. `productos` acá es el servicio que publican ("pagos
internacionales y mesa OTC", "despacho aduanero").

## Mensaje 1

Hola {first_name}, vi que {empresa} ofrece {productos}. {senal_frase}
En Stabled hacemos pagos a proveedores del exterior: se paga en bolivianos y el
proveedor recibe dólares por SWIFT.
¿Te cuento cómo trabajamos con empresas que hacen pagos para sus clientes?

## Mensaje 2 (3–4 días después)

{first_name}, un dato concreto: hoy nuestra tasa es Bs {tasa_hoy} por dólar y la
del banco Bs {tasa_banco}. ¿Te armo la comparación con un pago real de un cliente?

Las tasas del día las da el usuario. Sin tasas, no mandes este mensaje.

## Mensaje 3 (5–7 días después, salida)

{first_name}, no te escribo más por acá. Si los pagos al exterior los ve otra
persona en {empresa}, ¿me decís quién?
