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
