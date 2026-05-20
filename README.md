# Proyecto 10 — Docker + Amazon ECS: Image Processor

Servicio de procesamiento de imágenes para el catálogo de diseños de UñaPezuña. Contenerizado con Docker, almacenado en Amazon ECR y desplegado en Amazon ECS Fargate. Redimensiona y aplica watermark a las fotos del catálogo subidas desde el panel de administración. Las imágenes procesadas se guardan en Amazon S3.

El servicio opera a **0 tareas en reposo** (coste ~$0/mes) y se levanta en ~2 minutos bajo demanda.

Proyecto relacionado: [unapezuna.es](https://unapezuna.es)

## Servicios utilizados

- **Docker**: contenerización de la aplicación
- **Amazon ECR**: registro privado de imágenes Docker
- **Amazon ECS Fargate**: ejecución serverless de contenedores, sin gestión de servidores
- **Amazon S3**: almacenamiento de imágenes procesadas (`unapezuna-fotos/processed/`)
- **Amazon CloudWatch**: logs estructurados en JSON
- **Amazon IAM**: roles separados para ejecución (ECR + CloudWatch) y tarea (S3)
- **Flask + Pillow**: servidor HTTP y procesamiento de imágenes

## Arquitectura

```
POST /process (imagen multipart)
    → ECS Fargate Task (Flask + Pillow) — puerto 8080
        → Redimensiona (máx 1200px, mantiene proporción)
        → Aplica watermark (logo UñaPezuña, esquina inferior derecha, 20% del ancho)
        → Guarda en S3: unapezuna-fotos/processed/[uuid]-[nombre].jpg
    → { "status": "ok", "url": "https://unapezuna-fotos.s3.amazonaws.com/processed/..." }

Logs → CloudWatch: /ecs/unapezuna-image-processor
```

## Infraestructura

| Recurso | Valor |
|---------|-------|
| Región | us-east-1 |
| ECR Repository | unapezuna-image-processor |
| ECS Cluster | unapezuna-cluster (Fargate) |
| Task Definition | unapezuna-image-processor:2 · 0.25 vCPU · 0.5 GB RAM · Linux/X86_64 |
| ECS Service | unapezuna-image-processor-service-64636pb9 |
| IAM Task Role | unapezuna-ecs-task-role (AmazonS3FullAccess) |
| IAM Execution Role | ecsTaskExecutionRole (ECR + CloudWatch) |
| CloudWatch Log Group | /ecs/unapezuna-image-processor |
| Puerto contenedor | 8080 |
| S3 destino | unapezuna-fotos/processed/ |

### Roles IAM

| Rol | Quién lo usa | Para qué |
|-----|-------------|---------|
| ecsTaskExecutionRole | AWS (el agente de ECS) | Descargar imagen de ECR y escribir logs en CloudWatch |
| unapezuna-ecs-task-role | La aplicación Flask en ejecución | Escribir imágenes procesadas en S3 |

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | /health | Health check. Devuelve `{"status": "ok"}` |
| POST | /process | Recibe imagen (multipart, campo `image`). Devuelve URL de S3. |

### Ejemplo de uso

```bash
# Health check
curl http://[IP_PUBLICA]:8080/health

# Procesar imagen
curl -X POST http://[IP_PUBLICA]:8080/process \
  -F "image=@/ruta/a/foto.jpg" \
  -s | python3 -m json.tool

# Respuesta esperada
{
  "status": "ok",
  "url": "https://unapezuna-fotos.s3.amazonaws.com/processed/[uuid]-foto.jpg"
}
```

## Por qué ECS y no Lambda

UñaPezuña ya tiene 17 Lambdas para la lógica de negocio (reservas, clientes, disponibilidad). Este servicio requiere un enfoque diferente:

| Criterio | Lambda | ECS (este servicio) |
|----------|--------|-------------------|
| Pillow + librerías C del sistema | Complica los layers | Incluido en la imagen Docker |
| Tiempo de procesamiento | Imprevisible con imágenes grandes | Sin límite de duración |
| Entorno reproducible | Depende del runtime de Lambda | Controlado por el Dockerfile |

Las 17 Lambdas siguen siendo Lambda. Este servicio complementa la arquitectura sin reemplazarla.

## Estrategia de coste

| Elemento | Estado | Coste |
|----------|--------|-------|
| Imagen en ECR | Siempre guardada | ~$0.10/mes |
| ECS Service | 0 tareas (parado) | $0 |
| ECS Service activo (demo) | 1 tarea × 30 min | <$0.02 |

## Capturas

### ECR — imagen Docker almacenada
![ECR](capturas/p10-01-ecr-imagen.png)

### ECS — cluster activo
![ECS Cluster](capturas/p10-02-ecs-cluster.png)

### ECS — tarea en ejecución con IP pública y roles IAM
![ECS Tarea](capturas/p10-03-ecs-tarea-detalle.jpg)

### ECS — historial de tareas (revisión :1 detenida, :2 ejecutando)
![ECS Tareas](capturas/p10-03-ecs-tareas.png)

### API — respuesta con status ok y URL de S3
![API Response](capturas/p10-04-api-respuesta.png)

### CloudWatch — logs estructurados en JSON
![CloudWatch](capturas/p10-05-cloudwatch-logs.jpeg)

### Resultado — foto con watermark aplicado
![Watermark](capturas/p10-06-resultado-watermark.jpg)

## Estructura del proyecto

```
proyecto10-docker-unapezuna/
├── README.md
├── Dockerfile
├── watermark.png
├── .gitignore
├── app/
│   ├── main.py           ← procesamiento de imágenes (Pillow + S3)
│   ├── server.py         ← servidor Flask (endpoints HTTP)
│   └── requirements.txt
└── capturas/
    ├── p10-01-ecr-imagen.png
    ├── p10-02-ecs-cluster.png
    ├── p10-03-ecs-tarea-detalle.jpg
    ├── p10-03-ecs-tareas.png
    ├── p10-04-api-respuesta.png
    ├── p10-05-cloudwatch-logs.jpeg
    └── p10-06-resultado-watermark.jpg
```
