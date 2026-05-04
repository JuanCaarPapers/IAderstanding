export default function Home() {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

  return (
    <main style={{ fontFamily: "system-ui", padding: "2rem", maxWidth: "600px", margin: "0 auto" }}>
      <h1>Ianderstanding</h1>
      <p>Executive project assistant — MVP en construcción.</p>
      <p>
        <a href={`${apiUrl}/api/docs`}>API Docs (Swagger)</a>
        {" · "}
        <a href={`${apiUrl}/api/auth/google`}>Conectar con Google</a>
      </p>
      <p style={{ color: "#888", fontSize: "0.875rem" }}>
        Backend: <code>{apiUrl}</code>
      </p>
    </main>
  );
}
