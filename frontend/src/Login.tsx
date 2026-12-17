import { useState, type FormEvent } from 'react'
import { Eye, EyeOff, LockKeyhole, Mail, LoaderCircle, PackageCheck } from 'lucide-react'
import { api, errorMessage } from './api'
import { Brand, Notice } from './components'

export default function Login({ onLogin, message }: { onLogin: (token: string) => void; message: string }) {
  const [register, setRegister] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (register) await api('/auth/register', undefined, { method: 'POST', body: { email, password } })
      const result = await api<{ access_token: string }>('/auth/login', undefined, {
        method: 'POST', body: new URLSearchParams({ grant_type: 'password', username: email, password }),
      })
      onLogin(result.access_token)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }

  return <main className="login-layout">
    <section className="login-main">
      <Brand />
      <div className="login-form-wrap">
        <h1>{register ? 'Crea tu cuenta' : 'Bienvenido de nuevo'}</h1>
        <p>{register ? 'Regístrate para solicitar y seguir tus envíos.' : 'Ingresa a tu cuenta para gestionar tus operaciones.'}</p>
        <form className="login-form" onSubmit={submit}>
          <Notice message={error || message} error />
          <label className="field">Correo electrónico
            <span className="input-with-icon"><Mail size={19} /><input autoComplete="email" type="email" placeholder="nombre@empresa.com" value={email} onChange={event => setEmail(event.target.value)} required /></span>
          </label>
          <label className="field">Contraseña
            <span className="input-with-icon"><LockKeyhole size={19} />
              <input type={showPassword ? 'text' : 'password'} autoComplete={register ? 'new-password' : 'current-password'} placeholder={register ? 'Mínimo 12 caracteres' : 'Ingresa tu contraseña'} value={password} minLength={register ? 12 : undefined} maxLength={128} onChange={event => setPassword(event.target.value)} required />
              <button type="button" className="password-toggle" onClick={() => setShowPassword(value => !value)} aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}>{showPassword ? <EyeOff size={19} /> : <Eye size={19} />}</button>
            </span>
          </label>
          <button className="button primary login-submit" type="submit" disabled={busy}>{busy && <LoaderCircle size={19} className="animate-spin" />}{register ? 'Crear cuenta' : 'Iniciar sesión'}</button>
        </form>
        <p className="switch-auth">{register ? '¿Ya tienes una cuenta?' : '¿Aún no tienes una cuenta?'}{' '}
          <button type="button" className="text-link" onClick={() => { setRegister(value => !value); setError('') }}>{register ? 'Iniciar sesión' : 'Regístrate'}</button>
        </p>
      </div>
      <footer>© {new Date().getFullYear()} Nexo Logístico</footer>
    </section>
    <section className="login-visual" aria-label="Almacén logístico">
      <div className="login-visual-content">
        <span className="visual-icon"><PackageCheck size={29} strokeWidth={1.8} /></span>
        <h2>Tu operación logística, en un solo lugar.</h2>
        <p>Gestiona existencias, organiza pedidos y conoce el estado de cada envío.</p>
      </div>
    </section>
  </main>
}
