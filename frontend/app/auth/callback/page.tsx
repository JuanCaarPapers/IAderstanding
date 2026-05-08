'use client'

import { Suspense, useEffect } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { setToken } from '@/lib/auth'

function CallbackInner() {
  const router = useRouter()
  const params = useSearchParams()

  useEffect(() => {
    const token = params.get('token')
    if (token) {
      setToken(token)
      router.replace('/dashboard')
    } else {
      router.replace('/?error=auth_failed')
    }
  }, [params, router])

  return null
}

const loadingStyle: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  minHeight: '100dvh',
  fontFamily: 'var(--font-data)',
  fontSize: '12px',
  color: 'var(--text-3)',
  letterSpacing: '0.1em',
}

export default function AuthCallback() {
  return (
    <div style={loadingStyle}>
      <Suspense fallback={null}>
        <CallbackInner />
      </Suspense>
      AUTENTICANDO...
    </div>
  )
}
