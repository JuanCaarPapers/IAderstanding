import styles from './page.module.css'

const API = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'

export default function Home() {
  return (
    <main className={styles.root}>
      <div className={styles.grid} aria-hidden="true" />

      <div className={styles.content}>
        <div className={styles.eyebrow}>EXECUTIVE WORKSPACE INTELLIGENCE</div>

        <h1 className={styles.wordmark}>
          Iander<span className={styles.accent}>standing</span>
        </h1>

        <p className={styles.tagline}>
          Tu asistente ejecutivo.<br />
          Gmail · Calendar · Drive — sintetizado.
        </p>

        <a href={`${API}/api/auth/google`} className={styles.cta}>
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
            <path d="M17.64 9.2c0-.637-.057-1.251-.164-1.84H9v3.481h4.844c-.209 1.125-.843 2.078-1.796 2.717v2.258h2.908c1.702-1.567 2.684-3.874 2.684-6.615z" fill="#4285F4"/>
            <path d="M9 18c2.43 0 4.467-.806 5.956-2.184l-2.908-2.258c-.806.54-1.837.861-3.048.861-2.344 0-4.328-1.584-5.036-3.711H.957v2.332C2.438 15.983 5.482 18 9 18z" fill="#34A853"/>
            <path d="M3.964 10.708C3.786 10.168 3.685 9.593 3.685 9s.101-1.168.279-1.708V4.96H.957C.347 6.175 0 7.55 0 9s.348 2.825.957 4.04l3.007-2.332z" fill="#FBBC05"/>
            <path d="M9 3.58c1.321 0 2.508.454 3.44 1.345l2.582-2.58C13.463.891 11.426 0 9 0 5.482 0 2.438 2.017.957 4.958L3.964 7.29C4.672 5.163 6.656 3.58 9 3.58z" fill="#EA4335"/>
          </svg>
          Conectar con Google
        </a>

        <div className={styles.footnote}>
          Sólo lectura · Gmail · Calendar · Drive
        </div>
      </div>

      <div className={styles.bottomStrip}>
        <span>Ianderstanding © 2025</span>
        <a href={`${API}/api/docs`} target="_blank" rel="noopener noreferrer">
          API Docs
        </a>
      </div>
    </main>
  )
}
