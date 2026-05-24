"""
ai_processor.py
────────────────
Motor de IA para análisis de noticias y generación de contenido YouTube.
Soporta: OpenAI GPT-4, Claude (Anthropic), Google Gemini.
"""

import os
import json
import time
from typing import Dict, List, Optional, Literal
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

# ── Importaciones condicionales por proveedor ──────────────────────────────────
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False


AIProvider = Literal["openai", "anthropic", "gemini"]
ScriptStyle = Literal["aggressive", "investigative", "neutral", "sarcastic"]


# ── Prompts del sistema ────────────────────────────────────────────────────────

SYSTEM_PROMPT_ANALYST = """
Eres un experto analista político hondureño y estratega de contenido YouTube.
Conoces profundamente la política, economía y sociedad de Honduras.
Conoces todos los actores políticos: partidos, figuras, instituciones, escándalos.
Tu análisis es agudo, informado y orientado a generar contenido viral de calidad.
Responde siempre en español, con lenguaje natural y hondureño cuando sea apropiado.
Cuando se te pida JSON, responde ÚNICAMENTE con JSON válido, sin texto adicional.
"""

SYSTEM_PROMPT_WRITER = """
Eres un guionista experto para canales de YouTube políticos hondureños.
Sabes exactamente qué engancha a la audiencia hondureña: los escándalos políticos,
la corrupción, el humor sarcástico sobre la clase política, las revelaciones exclusivas.
Escribes guiones que mantienen a la gente pegada a la pantalla de principio a fin.
Usas un lenguaje directo, emocional y auténtico. Nunca eres aburrido.
Responde siempre en español hondureño natural.
"""


# ── Estilos de guion ───────────────────────────────────────────────────────────

STYLE_INSTRUCTIONS = {
    "aggressive": """
Estilo: AGRESIVO / CONFRONTACIONAL
- Usa un tono directo, apasionado y sin rodeos
- Confronta la hipocresía política de frente
- Habla como alguien indignado que dice lo que todos piensan pero nadie se atreve a decir
- Usa frases de impacto: "¡Esto es una vergüenza!", "¡El pueblo no puede más!", "¡Hay que decirlo!"
- Genera urgencia y acción en el espectador
- Incluye preguntas retóricas desafiantes
""",
    "investigative": """
Estilo: INVESTIGATIVO / PERIODÍSTICO
- Presenta la información como una investigación profunda
- Construye el caso con evidencias y datos
- Usa estructura: contexto → hallazgo → implicaciones → conclusión
- Mantén credibilidad y precisión factual
- Frases como "Según documentos obtenidos...", "Fuentes cercanas indican...", "Los datos revelan..."
- Genera sensación de estar descubriendo algo importante
""",
    "neutral": """
Estilo: NEUTRAL / PROFESIONAL
- Tono informativo y equilibrado
- Presenta múltiples perspectivas
- Lenguaje claro y accesible para todos los hondureños
- Cita fuentes concretas
- Evita adjetivos cargados ideológicamente
- Ideal para audiencia que busca información objetiva
""",
    "sarcastic": """
Estilo: SARCÁSTICO / HUMOR POLÍTICO
- Usa el sarcasmo y la ironía como herramientas críticas
- Mucha hondureñidad: coloquialismos, humor local
- Señala las contradicciones políticas con humor ácido
- Frases irónicas que hagan reír y pensar al mismo tiempo
- "¡Cómo no!", "¿Y quién lo diría?", "Sorpresa del siglo..."
- El humor no diluye la crítica, la hace más penetrante
""",
}


class AIProcessor:
    """
    Procesador de IA multi-proveedor para análisis de noticias
    y generación de contenido YouTube.
    """

    def __init__(
        self,
        provider: AIProvider = "openai",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.provider = provider
        self.api_key  = api_key or os.getenv(f"{provider.upper()}_API_KEY", "")
        self.model    = model or self._default_model()
        self._init_client()

    def _default_model(self) -> str:
        return {
            "openai":    "gpt-4o",
            "anthropic": "claude-opus-4-5",
            "gemini":    "gemini-1.5-pro",
        }.get(self.provider, "gpt-4o")

    def _init_client(self):
        if self.provider == "openai" and HAS_OPENAI:
            self.client = OpenAI(api_key=self.api_key)
        elif self.provider == "anthropic" and HAS_ANTHROPIC:
            self.client = anthropic.Anthropic(api_key=self.api_key)
        elif self.provider == "gemini" and HAS_GEMINI:
            genai.configure(api_key=self.api_key)
            self.client = genai.GenerativeModel(self.model)
        else:
            self.client = None
            logger.warning(f"Proveedor {self.provider} no disponible o sin API key")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=10))
    def _call_llm(self, prompt: str, system: str = SYSTEM_PROMPT_ANALYST,
                  max_tokens: int = 2000, temperature: float = 0.7) -> str:
        """Llamada unificada al LLM según el proveedor configurado."""
        if not self.client:
            return self._mock_response(prompt)

        try:
            if self.provider == "openai":
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user",   "content": prompt},
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                return resp.choices[0].message.content.strip()

            elif self.provider == "anthropic":
                resp = self.client.messages.create(
                    model=self.model,
                    max_tokens=max_tokens,
                    system=system,
                    messages=[{"role": "user", "content": prompt}],
                )
                return resp.content[0].text.strip()

            elif self.provider == "gemini":
                resp = self.client.generate_content(
                    f"{system}\n\n{prompt}",
                    generation_config=genai.types.GenerationConfig(
                        max_output_tokens=max_tokens,
                        temperature=temperature,
                    )
                )
                return resp.text.strip()

        except Exception as e:
            logger.error(f"Error en llamada LLM ({self.provider}): {e}")
            raise

    def _mock_response(self, prompt: str) -> str:
        """Respuesta de prueba cuando no hay API key configurada."""
        return json.dumps({
            "error": "Sin API key configurada",
            "message": "Configura tu API key en el archivo .env o en Configuración",
            "prompt_preview": prompt[:100] + "..."
        })

    # ── Análisis de noticias ───────────────────────────────────────────────────

    def analyze_news(self, article: Dict) -> Dict:
        """
        Análisis completo de una noticia:
        - Resumen ejecutivo
        - Análisis de sesgo político
        - Ángulos virales
        - Puntuación viral
        - Categoría temática
        """
        prompt = f"""
Analiza esta noticia hondureña y responde ÚNICAMENTE con JSON válido:

TÍTULO: {article.get('title', '')}
FUENTE: {article.get('source', '')}
CONTENIDO: {article.get('content', article.get('summary', ''))[:2000]}

Responde con este JSON exacto:
{{
    "resumen_ejecutivo": "3-4 oraciones del hecho principal",
    "puntos_clave": ["punto 1", "punto 2", "punto 3", "punto 4"],
    "actores_principales": ["actor1", "actor2"],
    "sesgo_politico": {{
        "score": 0.0,
        "descripcion": "análisis del sesgo",
        "leaning": "izquierda|derecha|centro|neutro"
    }},
    "angulos_virales": [
        {{"angulo": "descripción del ángulo viral", "potencial": 9}},
        {{"angulo": "segundo ángulo", "potencial": 7}}
    ],
    "controversias_detectadas": ["controversia 1", "controversia 2"],
    "viral_score": 8.5,
    "categoria": "corrupción|elecciones|economía|seguridad|internacional|social|otro",
    "sentimiento": "positivo|negativo|neutro|mixto",
    "palabras_clave_seo": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
    "comparacion_medios": "si hay diferentes versiones de la misma noticia, analízalas",
    "contexto_historico": "contexto relevante para el espectador hondureño",
    "recomendacion_tipo_video": "video_corto|video_largo|shorts|hilo_twitter"
}}
"""
        try:
            raw = self._call_llm(prompt, max_tokens=1500, temperature=0.3)
            # Limpiar y parsear JSON
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.error("Error parseando JSON del análisis")
            return {
                "resumen_ejecutivo": "Error en análisis automático",
                "viral_score": 5.0,
                "angulos_virales": [],
            }

    def compare_news_sources(self, articles: List[Dict]) -> Dict:
        """Comparar la misma noticia entre diferentes medios."""
        if len(articles) < 2:
            return {"comparison": "Se necesitan al menos 2 fuentes para comparar"}

        sources_text = "\n\n".join([
            f"FUENTE: {a['source']}\nTÍTULO: {a['title']}\nCONTENIDO: {a.get('content','')[:800]}"
            for a in articles[:5]
        ])

        prompt = f"""
Compara cómo diferentes medios hondureños cubren la misma noticia.

{sources_text}

Responde con JSON:
{{
    "resumen_global": "lo que todos coinciden",
    "diferencias_clave": ["diferencia 1", "diferencia 2"],
    "quien_cubre_mejor": "nombre del medio y por qué",
    "posibles_sesgos": {{"medio1": "sesgo detectado", "medio2": "sesgo detectado"}},
    "angulo_para_youtube": "el ángulo más interesante para un video político",
    "informacion_faltante": ["qué preguntas quedan sin responder"],
    "recomendacion": "cómo usarías esta comparación en tu video"
}}
"""
        try:
            raw = self._call_llm(prompt, max_tokens=1000)
            raw = raw.strip().lstrip("```json").rstrip("```")
            return json.loads(raw)
        except Exception as e:
            return {"error": str(e)}

    # ── Generación de títulos ──────────────────────────────────────────────────

    def generate_titles(self, article: Dict, analysis: Optional[Dict] = None) -> Dict:
        """Generar múltiples opciones de títulos YouTube."""
        context = ""
        if analysis:
            context = f"ANÁLISIS: {analysis.get('resumen_ejecutivo', '')}"

        prompt = f"""
Crea 12 títulos de YouTube para esta noticia política hondureña.

NOTICIA: {article.get('title', '')}
FUENTE: {article.get('source', '')}
{context}

Responde con JSON exacto:
{{
    "clickbait": [
        "Título clickbait 1 - impacto máximo",
        "Título clickbait 2"
    ],
    "seo": [
        "Título optimizado SEO 1",
        "Título optimizado SEO 2"
    ],
    "neutrales": [
        "Título neutral informativo 1",
        "Título neutral informativo 2"
    ],
    "shorts": [
        "Título Shorts 1 (máx 60 chars)",
        "Título Shorts 2"
    ],
    "mejor_recomendado": "El título que más recomiendas y por qué"
}}
"""
        try:
            raw = self._call_llm(prompt, max_tokens=800, temperature=0.8)
            raw = raw.strip().lstrip("```json").rstrip("```")
            return json.loads(raw)
        except Exception:
            return {
                "clickbait": [f"¡ESCÁNDALO! {article.get('title', '')}"],
                "seo": [article.get("title", "")],
                "neutrales": [article.get("title", "")],
                "shorts": [article.get("title", "")[:60]],
                "mejor_recomendado": article.get("title", ""),
            }

    def generate_description(self, article: Dict, titles: Dict, tags: List[str]) -> str:
        """Generar descripción completa de YouTube con timestamps."""
        prompt = f"""
Escribe una descripción completa y optimizada para YouTube sobre esta noticia política hondureña.

TÍTULO DEL VIDEO: {titles.get('mejor_recomendado', article.get('title', ''))}
NOTICIA: {article.get('title', '')}
RESUMEN: {article.get('summary', article.get('content', ''))[:500]}
FUENTE: {article.get('source', '')} - {article.get('url', '')}

La descripción debe incluir:
1. Párrafo de introducción (2-3 oraciones que enganchen)
2. Resumen de lo que verán en el video
3. Timestamps ficticios pero realistas (00:00 Intro, 01:30 ..., etc.)
4. Llamados a acción (suscribir, like, comentar, compartir)
5. Hashtags relevantes (#Honduras #Política #HondurasHoy etc.)
6. Links relevantes mencionados
7. Créditos / redes sociales del canal (deja [TUS_REDES] como placeholder)

Escribe en español, máximo 5000 caracteres.
"""
        return self._call_llm(prompt, system=SYSTEM_PROMPT_WRITER, max_tokens=1200)

    # ── Generación de guiones ──────────────────────────────────────────────────

    def generate_script(
        self,
        article: Dict,
        style: ScriptStyle = "neutral",
        analysis: Optional[Dict] = None,
        duration_minutes: int = 10,
    ) -> Dict:
        """
        Generar guion completo para video YouTube.
        
        Returns:
            Dict con script, hook, cta, notas de producción
        """
        style_instruction = STYLE_INSTRUCTIONS.get(style, STYLE_INSTRUCTIONS["neutral"])

        context = ""
        if analysis:
            puntos = "\n".join(f"- {p}" for p in analysis.get("puntos_clave", []))
            context = f"""
ANÁLISIS DE LA NOTICIA:
- Resumen: {analysis.get('resumen_ejecutivo', '')}
- Puntos clave: {puntos}
- Actores principales: {', '.join(analysis.get('actores_principales', []))}
- Contexto histórico: {analysis.get('contexto_historico', '')}
"""

        prompt = f"""
Escribe un guion COMPLETO para un video de YouTube de {duration_minutes} minutos sobre esta noticia.

NOTICIA: {article.get('title', '')}
FUENTE: {article.get('source', '')}
CONTENIDO: {article.get('content', article.get('summary', ''))[:2000]}
{context}

{style_instruction}

ESTRUCTURA DEL GUION:
1. HOOK (primeros 15 segundos) - debe ser IMPACTANTE, capturar inmediatamente
2. INTRODUCCIÓN (30-60 segundos) - presentar el tema, generar expectativa
3. DESARROLLO - la historia completa con todos los detalles relevantes
   - Sección 1: Contexto / Qué pasó
   - Sección 2: Los actores y sus roles
   - Sección 3: Implicaciones y consecuencias
   - Sección 4: Análisis y opinión (según estilo)
4. CONCLUSIÓN - resumen y llamado a la acción
5. OUTRO - suscripción, comentarios, próximo video

FORMATO: Escribe el guion como si fuera texto para leer en voz alta.
Incluye indicaciones de producción entre [CORCHETES] cuando sea relevante.
[B-ROLL: tipo de imagen] [GRÁFICO: descripción] [PAUSA] etc.
"""
        script_text = self._call_llm(
            prompt,
            system=SYSTEM_PROMPT_WRITER,
            max_tokens=3000,
            temperature=0.75,
        )

        # Generar hook separado (15 segundos)
        hook_prompt = f"""
Escribe SOLO el hook de 15 segundos para este video.
ESTILO: {style}
NOTICIA: {article.get('title', '')}

El hook debe:
- Comenzar con algo IMPACTANTE que detenga el scroll
- Generar curiosidad inmediata
- Hacer una promesa de valor
- Máximo 3-4 oraciones cortas

Solo el texto del hook, nada más.
"""
        hook = self._call_llm(hook_prompt, system=SYSTEM_PROMPT_WRITER, max_tokens=200, temperature=0.9)

        # CTA final
        cta_prompt = f"""
Escribe 3 versiones de llamado a la acción (CTA) final para un video político hondureño.
ESTILO: {style}
Cada CTA en 2-3 oraciones. Formato: solo las 3 CTAs separadas por ---
"""
        cta_text = self._call_llm(cta_prompt, max_tokens=300, temperature=0.8)
        ctas = [c.strip() for c in cta_text.split("---") if c.strip()]

        return {
            "style": style,
            "full_script": script_text,
            "hook_15s": hook,
            "ctas": ctas[:3],
            "estimated_duration": f"{duration_minutes} minutos",
            "word_count": len(script_text.split()),
            "model_used": f"{self.provider}/{self.model}",
        }

    # ── Shorts ────────────────────────────────────────────────────────────────

    def generate_shorts(self, article: Dict, count: int = 5) -> List[Dict]:
        """Generar múltiples ideas de YouTube Shorts a partir de una noticia."""
        prompt = f"""
Genera {count} ideas de YouTube Shorts (60 segundos máx) para esta noticia política hondureña.

NOTICIA: {article.get('title', '')}
RESUMEN: {article.get('summary', article.get('content', ''))[:1000]}

Para cada Short, responde con JSON array:
[
    {{
        "numero": 1,
        "titulo": "título del short (máx 60 chars)",
        "hook": "primeras 2-3 frases de impacto",
        "guion": "guion completo del short (máx 150 palabras)",
        "tipo": "dato_impactante|pregunta|revelacion|reaccion|contexto",
        "hashtags": ["#tag1", "#tag2", "#tag3"],
        "texto_pantalla": "texto que aparece en la pantalla"
    }}
]

Solo JSON válido, sin texto adicional.
"""
        try:
            raw = self._call_llm(prompt, system=SYSTEM_PROMPT_WRITER, max_tokens=2000, temperature=0.8)
            raw = raw.strip().lstrip("```json").rstrip("```")
            return json.loads(raw)
        except Exception as e:
            logger.error(f"Error generando shorts: {e}")
            return [{"numero": 1, "titulo": article.get("title", "")[:60], "error": str(e)}]

    # ── Thumbnails ────────────────────────────────────────────────────────────

    def generate_thumbnail_prompt(self, article: Dict, title: str, style: str = "dramatic") -> str:
        """Generar prompt para generación de thumbnail con DALL-E o Flux."""
        prompt = f"""
Crea un prompt en inglés para generar una imagen de thumbnail de YouTube.
Debe ser visual, impactante y apropiado para noticias políticas de Honduras.

TÍTULO DEL VIDEO: {title}
NOTICIA: {article.get('title', '')}
ESTILO: {style}

El prompt debe describir:
- Una escena visual poderosa relacionada con la noticia
- Colores dominantes (rojo, azul, negro para impacto político)
- Composición y elementos visuales
- Sin texto en la imagen (el texto se agrega después)
- Estilo cinematográfico/profesional

Responde SOLO con el prompt en inglés, máximo 200 palabras.
"""
        return self._call_llm(prompt, max_tokens=300, temperature=0.7)

    # ── Análisis de tendencias ────────────────────────────────────────────────

    def analyze_trends(self, articles: List[Dict]) -> Dict:
        """Analizar tendencias de los artículos recientes."""
        if not articles:
            return {}

        titles = "\n".join(f"- {a.get('title', '')}" for a in articles[:30])
        prompt = f"""
Analiza estas noticias recientes de Honduras y encuentra tendencias.

NOTICIAS:
{titles}

Responde con JSON:
{{
    "temas_calientes": [
        {{"tema": "nombre del tema", "frecuencia": 5, "urgencia": "alta|media|baja", "descripcion": "..."}}
    ],
    "personajes_del_momento": ["personaje1", "personaje2"],
    "tendencia_general": "descripción de la tendencia política/social principal",
    "oportunidades_contenido": [
        {{"idea": "idea de video", "potencial": 9, "razon": "por qué funcionaría"}}
    ],
    "alertas": ["algo que está por explotar o necesita atención urgente"]
}}
"""
        try:
            raw = self._call_llm(prompt, max_tokens=1200, temperature=0.4)
            raw = raw.strip().lstrip("```json").rstrip("```")
            return json.loads(raw)
        except Exception as e:
            logger.error(f"Error analizando tendencias: {e}")
            return {"error": str(e)}

    # ── Análisis de competencia ───────────────────────────────────────────────

    def analyze_competition(self, channel_data: List[Dict]) -> Dict:
        """Analizar competencia en YouTube Honduras."""
        channels_text = "\n".join([
            f"Canal: {c.get('name')} | Subs: {c.get('subscribers')} | "
            f"Video reciente: {c.get('latest_video', '')}"
            for c in channel_data[:10]
        ])
        prompt = f"""
Analiza estos canales de YouTube de política hondureña y da recomendaciones estratégicas.

CANALES COMPETENCIA:
{channels_text}

Responde con JSON:
{{
    "gaps_contenido": ["oportunidad 1 que nadie cubre", "oportunidad 2"],
    "formatos_populares": ["formato 1", "formato 2"],
    "frecuencia_recomendada": "x videos por semana y cuándo publicar",
    "diferenciadores": ["cómo diferenciarse de la competencia"],
    "temas_saturados": ["temas que todos cubren - evitar o hacerlo diferente"],
    "estrategia_recomendada": "estrategia general para dominar el nicho"
}}
"""
        try:
            raw = self._call_llm(prompt, max_tokens=800)
            raw = raw.strip().lstrip("```json").rstrip("```")
            return json.loads(raw)
        except Exception as e:
            return {"error": str(e)}

    def generate_voiceover_script(self, script: str) -> str:
        """
        Adaptar guion para síntesis de voz (ElevenLabs, Play.ht).
        Agrega pausas, énfasis y marcadores SSML.
        """
        prompt = f"""
Adapta este guion para síntesis de voz profesional con ElevenLabs.
Agrega marcadores entre corchetes para pausas [PAUSA_CORTA] [PAUSA_LARGA],
énfasis en palabras clave [ÉNFASIS], y ajusta el ritmo para que suene natural.

GUION ORIGINAL:
{script[:3000]}

Devuelve el guion adaptado, listo para síntesis de voz.
"""
        return self._call_llm(prompt, max_tokens=3000, temperature=0.3)
