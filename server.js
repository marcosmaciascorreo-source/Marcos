import express from "express";
import Anthropic from "@anthropic-ai/sdk";
import { fileURLToPath } from "url";
import { dirname, join } from "path";

const __dirname = dirname(fileURLToPath(import.meta.url));
const app = express();
app.use(express.json({ limit: "20mb" }));
app.use(express.static(join(__dirname, "public")));

const client = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY });

app.post("/analyze", async (req, res) => {
  const { image, mediaType } = req.body;

  if (!image) {
    return res.status(400).json({ error: "No se recibió imagen." });
  }

  try {
    const message = await client.messages.create({
      model: "claude-haiku-4-5-20251001",
      max_tokens: 1024,
      messages: [
        {
          role: "user",
          content: [
            {
              type: "image",
              source: {
                type: "base64",
                media_type: mediaType || "image/jpeg",
                data: image,
              },
            },
            {
              type: "text",
              text: `Analiza esta imagen de comida y proporciona una estimación detallada de calorías.

Responde SIEMPRE en español con el siguiente formato JSON exacto:
{
  "alimentos": [
    { "nombre": "nombre del alimento", "cantidad": "cantidad estimada", "calorias": número }
  ],
  "total_calorias": número,
  "notas": "observaciones adicionales sobre la estimación"
}

Si no ves comida en la imagen, responde:
{ "error": "No se detectó comida en la imagen." }

Solo responde con el JSON, sin texto adicional.`,
            },
          ],
        },
      ],
    });

    const text = message.content[0].text.trim();
    // Strip markdown code blocks if present
    const clean = text.replace(/^```(?:json)?\n?/, "").replace(/\n?```$/, "");
    const result = JSON.parse(clean);
    res.json(result);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: "Error al analizar la imagen. Verifica tu API key." });
  }
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`\n✅ Servidor listo en http://localhost:${PORT}`);
  console.log("📷 Abre esa URL en tu navegador para usar la app\n");
});
