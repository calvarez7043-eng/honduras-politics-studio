# 🇭🇳 Honduras Politics AI Studio

> **La herramienta más potente para creadores de contenido político hondureño.**  
> Scraping multi-fuente · Análisis de IA · Guiones listos · Publicación automática a YouTube.

---

## 📋 Tabla de contenidos

1. [Características](#-características)
2. [Arquitectura del sistema](#-arquitectura-del-sistema)
3. [Requisitos previos](#-requisitos-previos)
4. [Instalación paso a paso](#-instalación-paso-a-paso)
5. [Configuración de API Keys](#-configuración-de-api-keys)
6. [Configuración de YouTube OAuth](#-configuración-de-youtube-oauth)
7. [Estructura de archivos](#-estructura-de-archivos)
8. [Guía de uso](#-guía-de-uso)
9. [Módulos y páginas](#-módulos-y-páginas)
10. [Resolución de problemas](#-resolución-de-problemas)
11. [Costos estimados de API](#-costos-estimados-de-api)
12. [Roadmap](#-roadmap)

---

## 🚀 Características

### Búsqueda Inteligente Multi-Fuente
- Scraping automático de **13+ medios hondureños**: La Prensa, El Heraldo, Tiempo Digital, Criterio HN, Confidencial HN, Radio América, Proceso Digital, Hable Como Habla, El Pulso HN, Diario El Mundo + CNN Español, BBC Mundo, Telesur.
- Integración con **Google News RSS**, **NewsAPI** y feeds RSS nativos.
- Actualización automática cada **30 minutos** en segundo plano.
- Deduplicación inteligente por hash de título.
- Puntuación viral estimada automáticamente.

### IA Avanzada de Análisis
- Resumen ejecutivo neutral + **análisis de sesgo político** (escala -1 a +1).
- Detección de **ángulos virales** y controversias.
- **Comparación entre diferentes medios** de la misma noticia.
- Análisis de tendencias: qué temas están explotando en Honduras.
- Soporte para **OpenAI GPT-4o**, **Anthropic Claude** y **Google Gemini**.

### Generación de Contenido YouTube
- **12 títulos** automáticos: clickbait, SEO, neutrales y para Shorts.
- **Descripción completa** con timestamps, hashtags y CTAs.
- **Guion completo listo para grabar** en 4 estilos:
  - 🔥 Agresivo/confrontacional
  - 🔍 Investigativo
  - 📰 Neutral-profesional
  - 😏 Sarcástico/humor
- Hook de 15 segundos + llamados a acción fuertes.
- **Script de voz en off** compatible con ElevenLabs, Play.ht, etc.

### Imágenes y Visuales
- Búsqueda automática en **Pexels, Unsplash y Pixabay**.
- **Generación de thumbnails con DALL-E 3** (1280×720 px).
- Creación de thumbnails con **PIL** (sin costo adicional): 4 paletas de color.
- Secuencia visual recomendada para el video.

### Automatización Avanzada
- **Modo Shorts**: genera 3-8 Shorts por noticia automáticamente.
- Sistema de **Proyectos**: agrupa noticias para videos largos.
- **Exportación ZIP** con guion, descripción, títulos, análisis y thumbnails.
- Base de datos **SQLite** con historial completo.
- **Scheduler** en background (APScheduler).

### Publicación a YouTube
- Integración completa con **YouTube Data API v3**.
- Subida de video con metadata, tags, thumbnail y **programación automática**.
- Estadísticas de videos anteriores.
- Análisis de competencia (búsqueda de canales hondureños).

---

## 🏗️ Arquitectura del sistema

```
Honduras Politics AI Studio
├── main.py                    # Punto de entrada, routing, CSS global
├── scraper.py                 # Scraping multi-fuente + NewsAPI
├── ai_processor.py            # IA: análisis, guiones, títulos, etc.
├── youtube_manager.py         # YouTube API OAuth + upload
├── thumbnail_generator.py     # Imágenes stock + DALL-E + PIL
│
├── database/
│   └── db_manager.py          # SQLite: noticias, proyectos, historial
│
├── components/
│   ├── sidebar.py             # Navegación + estado de APIs
│   └── header.py             # Cabecera de página
│
├── pages/
│   ├── dashboard.py           # Panel principal con KPIs
│   ├── news_feed.py          # Feed de noticias con filtros
│   ├── content_studio.py     # Estudio de generación de contenido
│   ├── projects.py           # Gestor de proyectos
│   ├── shorts_generator.py   # Generador de YouTube Shorts
│   ├── youtube_publisher.py  # Publicación a YouTube
│   ├── competition.py        # Análisis de competencia
│   └── settings.py           # Configuración y API keys
│
├── utils/
│   ├── session_state.py      # Inicialización de estado global
│   └── scheduler.py          # Scheduler de scraping automático
│
├── data/                      # Creado automáticamente
│   ├── studio.db             # Base de datos SQLite
│   └── client_secrets.json  # Credenciales YouTube (añadir manualmente)
│
├── exports/                   # Creado automáticamente
│   └── thumbnails/           # Thumbnails generados
│
├── .env                       # Variables de entorno (crear desde .env.example)
├── .env.example              # Plantilla de configuración
└── requirements.txt          # Dependencias Python
```

---

## 💻 Requisitos previos

| Requisito | Versión mínima | Notas |
|-----------|---------------|-------|
| Python    | 3.10+         | Recomendado 3.11 |
| pip       | 23+           | `pip install --upgrade pip` |
| Git       | cualquiera    | Para clonar el repositorio |
| RAM       | 4 GB          | 8 GB recomendado |
| Espacio   | 2 GB          | Para dependencias y exports |

### Sistema operativo
Compatible con **Windows 10/11**, **macOS 12+** y **Ubuntu 20.04+**.

---

## 📦 Instalación paso a paso

### Paso 1 — Clonar o descargar el proyecto

```bash
# Opción A: clonar desde git
git clone https://github.com/tu-usuario/honduras-politics-studio.git
cd honduras-politics-studio

# Opción B: descomprimir ZIP descargado
unzip honduras-politics-studio.zip
cd honduras-politics-studio
```

### Paso 2 — Crear entorno virtual

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

> ⚠️ Siempre trabaja con el entorno virtual activado. Verás `(venv)` al inicio del prompt.

### Paso 3 — Instalar dependencias

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Este proceso puede tardar **3-8 minutos** dependiendo de tu conexión.

### Paso 4 — Configurar variables de entorno

```bash
# Copia la plantilla
cp .env.example .env

# Edita el archivo con tu editor favorito
# Windows:  notepad .env
# macOS:    open -e .env
# Linux:    nano .env  o  vim .env
```

Rellena al menos **una API key de IA** (OpenAI, Anthropic o Gemini). El resto son opcionales para funcionalidad básica.

### Paso 5 — Crear carpetas necesarias

```bash
mkdir -p data exports/thumbnails
```

### Paso 6 — Iniciar la aplicación

```bash
streamlit run main.py
```

La aplicación se abrirá automáticamente en tu navegador en `http://localhost:8501`.

---

## 🔑 Configuración de API Keys

### OpenAI (Recomendado para empezar)

1. Ve a [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. Crea una cuenta o inicia sesión
3. Haz clic en **"Create new secret key"**
4. Copia la key (empieza con `sk-...`)
5. Pégala en `.env`:
   ```
   OPENAI_API_KEY=sk-tu-key-aqui
   AI_PROVIDER=openai
   ```
6. **Carga tu crédito**: ve a *Billing > Add payment method* (mínimo $5 USD para empezar)

> 💡 **Costo estimado**: GPT-4o cuesta ~$0.005 por análisis completo de noticia. Con $10 tienes ~2,000 análisis.

### Anthropic Claude

1. Ve a [console.anthropic.com](https://console.anthropic.com)
2. Crea cuenta → **API Keys → Create Key**
3. Copia la key (empieza con `sk-ant-...`)
4. En `.env`:
   ```
   ANTHROPIC_API_KEY=sk-ant-tu-key-aqui
   AI_PROVIDER=anthropic
   ```

### Google Gemini (Opción gratuita)

1. Ve a [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Haz clic en **"Create API Key"**
3. Selecciona un proyecto de Google Cloud (o crea uno)
4. En `.env`:
   ```
   GEMINI_API_KEY=AIza-tu-key-aqui
   AI_PROVIDER=gemini
   ```

> 💡 Gemini 1.5 Flash tiene una capa gratuita generosa (60 requests/minuto). Ideal para empezar sin costo.

### NewsAPI

1. Ve a [newsapi.org/register](https://newsapi.org/register)
2. Registro gratuito → copia tu API key
3. En `.env`: `NEWS_API_KEY=tu-key`

> Plan gratuito: 100 requests/día. Suficiente para uso personal.

### Pexels (Imágenes gratis)

1. Ve a [pexels.com/api](https://www.pexels.com/api/)
2. Haz clic en **"Get Started"** → registro gratuito
3. Copia tu API key
4. En `.env`: `PEXELS_API_KEY=tu-key`

### Unsplash

1. Ve a [unsplash.com/developers](https://unsplash.com/developers)
2. **"Register as a developer"** → crea una nueva app
3. Copia el **Access Key**
4. En `.env`: `UNSPLASH_API_KEY=tu-access-key`

### Pixabay

1. Ve a [pixabay.com/api/docs](https://pixabay.com/api/docs/)
2. Registro gratuito → tu key aparece en la documentación
3. En `.env`: `PIXABAY_API_KEY=tu-key`

---

## 📺 Configuración de YouTube OAuth

Esta es la configuración más compleja pero necesaria para publicar videos directamente.

### Paso 1 — Google Cloud Console

1. Ve a [console.cloud.google.com](https://console.cloud.google.com)
2. Haz clic en **"Seleccionar proyecto"** → **"Nuevo proyecto"**
3. Nombre: `Honduras Politics Studio` → **Crear**

### Paso 2 — Habilitar YouTube Data API v3

1. En el menú izquierdo: **APIs y servicios → Biblioteca**
2. Busca `YouTube Data API v3`
3. Haz clic en **"Habilitar"**

### Paso 3 — Crear credenciales OAuth

1. Ve a **APIs y servicios → Credenciales**
2. Haz clic en **"+ Crear credenciales" → "ID de cliente de OAuth"**
3. Si te pide configurar la pantalla de consentimiento:
   - Tipo de usuario: **Externo**
   - Nombre de la app: `Honduras Politics Studio`
   - Correo de soporte: tu email
   - Guarda y continúa (puedes dejar el resto vacío)
4. De vuelta en Credenciales → Tipo de aplicación: **Aplicación de escritorio**
5. Nombre: `Studio Desktop`
6. Haz clic en **"Crear"**

### Paso 4 — Descargar y colocar el archivo

1. En la ventana que aparece, haz clic en **"Descargar JSON"**
2. Renombra el archivo a `client_secrets.json`
3. Cópialo a la carpeta `data/`:
   ```
   data/client_secrets.json
   ```

### Paso 5 — Agregar tu cuenta como usuario de prueba

1. Ve a **APIs y servicios → Pantalla de consentimiento de OAuth**
2. Baja hasta **"Usuarios de prueba"**
3. Haz clic en **"+ Add Users"**
4. Agrega el email de tu cuenta de YouTube
5. Guarda

### Paso 6 — Conectar en la app

1. Abre la app → ve a **YouTube** en el menú lateral
2. Haz clic en **"Conectar con YouTube"**
3. Se abrirá tu navegador → selecciona tu cuenta de Google
4. Acepta los permisos (verás advertencia de "app no verificada" → haz clic en "Avanzado" → "Ir a Honduras Politics Studio")
5. ✅ Conectado. El token se guarda en `data/youtube_token.pickle` para futuras sesiones.

---

## 🗂️ Estructura de archivos

```
honduras-politics-studio/
│
├── 📄 main.py                    Punto de entrada + CSS global + routing
├── 📄 scraper.py                 Web scraping + RSS + NewsAPI
├── 📄 ai_processor.py            Análisis IA + generación de contenido
├── 📄 youtube_manager.py         YouTube API v3 + OAuth
├── 📄 thumbnail_generator.py     Imágenes stock + DALL-E + PIL
├── 📄 requirements.txt           Dependencias Python
├── 📄 .env.example              Plantilla de configuración
├── 📄 .env                      Tu configuración (NO subir a git)
│
├── 📁 database/
│   └── db_manager.py            Base de datos SQLite
│
├── 📁 components/
│   ├── sidebar.py               Navegación lateral
│   └── header.py               Cabecera de página
│
├── 📁 pages/
│   ├── dashboard.py            Panel principal
│   ├── news_feed.py           Feed de noticias
│   ├── content_studio.py      Estudio de contenido
│   ├── projects.py            Proyectos
│   ├── shorts_generator.py    YouTube Shorts
│   ├── youtube_publisher.py   Publicación YouTube
│   ├── competition.py         Análisis competencia
│   └── settings.py            Configuración
│
├── 📁 utils/
│   ├── session_state.py       Estado global de la sesión
│   └── scheduler.py          Scheduler de scraping
│
├── 📁 data/                   (creado automáticamente)
│   ├── studio.db             Base de datos SQLite
│   └── client_secrets.json  Credenciales YouTube (añadir manualmente)
│
└── 📁 exports/               (creado automáticamente)
    └── thumbnails/           Thumbnails generados
```

---

## 📖 Guía de uso

### Primera vez

1. **Scraping inicial**: en el sidebar haz clic en **"🔄 Actualizar Noticias"** para poblar la base de datos.
2. **Configura tu IA**: ve a ⚙️ Configuración → ingresa tu API key → guarda.
3. **Explora el Dashboard**: verás métricas, noticias recientes y actividad.

### Flujo de trabajo típico

```
📰 Noticias  →  🔬 Analizar  →  ✍️ Estudio de Contenido  →  📤 Publicar
```

1. **Noticias**: filtra por fuente, categoría o búsqueda. Marca con ⭐ las interesantes.
2. **Analizar**: haz clic en "Analizar" en cualquier noticia para ver el análisis de IA (sesgo, ángulos virales, actores).
3. **Estudio de Contenido**: selecciona una noticia → genera títulos → elige estilo → genera guion completo.
4. **Thumbnails**: busca imágenes stock o genera con DALL-E / PIL.
5. **Exportar**: descarga un ZIP con todo el contenido listo.
6. **Publicar**: sube directamente a YouTube con metadata completa.

### Proyectos multi-noticia

Para videos largos que cubren varios temas:
1. Ve a **Proyectos → Nuevo Proyecto**
2. Asigna un nombre y selecciona 3-10 noticias relacionadas
3. Genera el contenido del proyecto completo
4. Exporta o publica

### Shorts automáticos

1. Ve a **Shorts Generator**
2. Selecciona una noticia
3. Elige cuántos Shorts generar (3-8)
4. La IA crea guiones diferenciados por tipo: dato impactante, pregunta, revelación, reacción, contexto.

---

## 🎛️ Módulos y páginas

### 📊 Dashboard
- **KPIs**: total de noticias, noticias hoy, puntuación viral promedio, proyectos activos, videos subidos.
- **Feed rápido**: 8 noticias recientes con código de color por viralidad.
- **Gráfico de fuentes**: distribución de noticias por medio.
- **Actividad reciente**: últimas acciones del sistema.

### 📰 Feed de Noticias
- **Filtros**: búsqueda de texto, fuente, categoría, solo destacadas.
- **Tarjetas**: título, fuente, fecha, puntuación viral, badges VIRAL/TRENDING.
- **Acciones por noticia**: Generar Contenido, Analizar (IA inline), Crear Shorts, Destacar, Ver fuente.

### ✍️ Estudio de Contenido
La página más potente:
1. **Selector de noticia** con vista previa
2. **Análisis de IA**: resumen, ángulos virales, sesgo, keywords SEO
3. **Comparación de fuentes**: cómo diferentes medios cubren la misma historia
4. **Títulos**: 12 títulos en 4 categorías con selector "Usar este"
5. **Guion completo**: 4 estilos, duración ajustable, con hook y CTAs
6. **Descripción YouTube**: lista para copiar-pegar
7. **Visuals**: stock + DALL-E + PIL thumbnail builder
8. **Exportar ZIP**: todo el contenido empaquetado

### 📁 Proyectos
- Crear proyectos con múltiples noticias
- Ciclo de estado: Borrador → Listo → Publicado
- Generar contenido consolidado del proyecto
- Exportar proyecto completo

### 🎬 Shorts Generator
- Genera 3-8 Shorts por noticia
- Grid de 2 columnas con badges de tipo por color
- Descarga individual o masiva en ZIP

### 📤 YouTube Publisher
- Estado de conexión OAuth
- Subida de video: archivo, título, descripción, tags, categoría, privacidad, programación
- Historial de uploads con estadísticas
- Gestión de videos del canal

### 🔍 Análisis de Competencia
- Busca en YouTube por término (ej: "Honduras política")
- Muestra videos de otros canales con métricas
- Botón "Crear mi versión" por cada video
- **Análisis estratégico de IA**: gaps, formatos populares, diferenciadores, estrategia recomendada

### ⚙️ Configuración
- Proveedor de IA con selector visual
- Todas las API keys con campos enmascarados
- Intervalo de scraping
- Estilo y duración por defecto
- Tabla de pricing y links de todas las APIs
- Indicadores de estado de cada conexión

---

## 🔧 Resolución de problemas

### La app no inicia

```bash
# Verifica que el entorno está activado
which python  # debe mostrar la ruta de venv

# Reinstala dependencias
pip install -r requirements.txt --upgrade

# Inicia con más información de debug
streamlit run main.py --logger.level=debug
```

### Error "ModuleNotFoundError"

```bash
pip install nombre-del-modulo
# o reinstala todo:
pip install -r requirements.txt
```

### El scraping no trae noticias

1. Verifica tu conexión a internet
2. Algunos sitios pueden bloquear el scraper — es normal
3. Añade una NewsAPI key para mayor cobertura
4. Haz clic en "Actualizar Noticias" manualmente en el sidebar

### Error de YouTube OAuth

- Asegúrate de que `data/client_secrets.json` existe y tiene el formato correcto
- Verifica que tu email está en "Usuarios de prueba" en Google Cloud Console
- Borra `data/youtube_token.pickle` y vuelve a autenticarte
- La advertencia "app no verificada" es normal para apps en modo de prueba

### La IA no responde

1. Ve a ⚙️ Configuración y verifica el indicador de estado de la API
2. Comprueba que la key en `.env` es correcta (sin espacios ni comillas)
3. Verifica que tienes crédito disponible en tu cuenta de OpenAI/Anthropic
4. Prueba cambiar a otro proveedor (ej: Gemini gratuito)

### Thumbnails no se generan con DALL-E

- DALL-E 3 requiere cuenta OpenAI con crédito. Costo: ~$0.04 por imagen.
- Alternativa gratuita: usa el generador PIL integrado o busca imágenes stock.

### La app va lenta

```bash
# Aumenta el límite de memoria de Streamlit
streamlit run main.py --server.maxUploadSize=200
```

- El primer scraping puede tardar 2-3 minutos mientras visita los 13 sitios.
- Los análisis de IA tardan 5-15 segundos dependiendo del proveedor.

---

## 💰 Costos estimados de API

| Servicio | Plan | Costo estimado | Uso en la app |
|----------|------|----------------|---------------|
| OpenAI GPT-4o | Pay-per-use | ~$0.005/análisis | Análisis + guiones |
| Anthropic Claude | Pay-per-use | ~$0.006/análisis | Análisis + guiones |
| Google Gemini Flash | **Gratuito** | $0 (60 req/min) | Análisis + guiones |
| NewsAPI | **Gratuito** | $0 (100 req/día) | Feed de noticias |
| Pexels | **Gratuito** | $0 | Imágenes stock |
| Unsplash | **Gratuito** | $0 (50 req/hora) | Imágenes stock |
| Pixabay | **Gratuito** | $0 | Imágenes stock |
| DALL-E 3 | Pay-per-use | ~$0.04/imagen | Thumbnails IA |
| YouTube API | **Gratuito** | $0 (10,000 unidades/día) | Upload + estadísticas |

> **Stack 100% gratuito posible**: Gemini Flash + NewsAPI + Pexels/Unsplash/Pixabay + PIL thumbnails + YouTube API. Solo pagas si usas DALL-E o sobrepasas los límites gratuitos.

---

## 🗺️ Roadmap

### v1.1 (próximamente)
- [ ] Integración con **ElevenLabs** para generación de voz en off
- [ ] Exportación de proyecto **CapCut** (.capcut)
- [ ] Sugerencias de música de fondo con Epidemic Sound API
- [ ] Análisis de sentimiento en comentarios de YouTube

### v1.2
- [ ] **Modo automatización total**: de noticia a video programado sin intervención manual
- [ ] Integración con **Canva API** para thumbnails profesionales
- [ ] Soporte para **TikTok API**
- [ ] Panel de **Google Analytics** integrado

### v2.0
- [ ] Multi-canal (gestiona varios canales de YouTube)
- [ ] **Colaboración en equipo** (múltiples usuarios)
- [ ] App móvil (Streamlit Cloud)
- [ ] Integración con **Telegram Bot** para alertas de noticias virales

---

## 📄 Licencia

MIT License — libre para uso personal y comercial.

---

## 🤝 Contribuciones

¿Encontraste un bug o quieres añadir una fuente hondureña?  
Abre un issue o pull request. ¡Toda contribución es bienvenida!

---

## ✉️ Soporte

Si tienes problemas con la instalación o configuración, crea un issue en el repositorio con:
1. Tu sistema operativo y versión de Python
2. El error completo (copia y pega el traceback)
3. Los pasos que seguiste

---

*Construido con ❤️ para el ecosistema de medios independientes de Honduras.*
