# Fuente de datos: Bookeau

Bookeau registra las reservas y encuestas de las tutorías de CupiTaller. La coordinación entrega los archivos Excel por período en `data/bronce/Bookeau/`. La capa Bronze conserva esos archivos; Silver normaliza sus columnas y formatos, y Gold aplica las reglas de negocio para los análisis.

## Encuestas previas a la reserva

La carpeta `data/bronce/Bookeau/Encuesta Reserva Express` contiene las respuestas previas a una tutoría Express. `data/bronce/Bookeau/Encuesta Reserva Normal` contiene las respuestas previas a una tutoría Normal de Introducción a la Programación. Estas encuestas registran el propósito de la sesión y la aceptación de las condiciones del servicio.

Las encuestas previas tienen registros desde octubre de 2019 y no cubren todos los períodos de Reservas. No debe interpretarse la ausencia de un archivo como ausencia de solicitudes.

## Encuestas de satisfacción

Las carpetas `data/bronce/Bookeau/Encuesta Express` y `data/bronce/Bookeau/Encuesta Normal` contienen las respuestas posteriores a las tutorías de cada modalidad. Incluyen la calificación de la ayuda del tutor y comentarios sobre el curso y la sesión. Algunos archivos están vacíos; las respuestas disponibles no representan necesariamente a todos los estudiantes atendidos.

## Reservas

La carpeta `data/bronce/Bookeau/Reservas` contiene las solicitudes de tutoría, su fecha, servicio, modalidad y estado. Los nombres de archivo identifican el período: por ejemplo, `Reservas202010.xlsx` corresponde a 2020-10. La exportación incluye solicitudes en cola y cancelaciones, por lo que una fila no equivale a una tutoría realizada.

## Horarios y oferta

La carpeta `data/bronce/Bookeau/horarios` contiene la oferta agregada por período, día de la semana y hora. Registra cupos disponibles y reservados, asistencias, inasistencias, cancelaciones y lista de espera para la categoría Tutor Presencial. Su grano es una franja del período, no una sesión en una fecha concreta.

## Procesamiento y acceso

Los archivos de reservas y encuestas contienen identificadores y comentarios de estudiantes y monitores; los datos reales no se distribuyen en el repositorio. Las instrucciones para ejecutar el flujo con datos reales o ficticios están en [Datos](../../data/README.md). Las reglas de negocio y las definiciones de los indicadores están en el [README del proyecto](../../README.md#reglas-de-negocio).
