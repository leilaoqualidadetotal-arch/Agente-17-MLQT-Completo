import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

export function AuthScreen({ onAuth }) {
  const [isLogin, setIsLogin] = useState(true);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(''); setLoading(true);
    const endpoint = isLogin ? '/api/auth/login' : '/api/auth/register';
    const body = isLogin ? { email, password } : { name, email, password };
    try {
      const res = await fetch(`${BACKEND_URL}${endpoint}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
      });
      const data = await res.json();
      if (data.error) { setError(data.error); } else {
        localStorage.setItem('user', JSON.stringify(data));
        onAuth(data);
      }
    } catch (e) { setError('Erro de conexao'); }
    setLoading(false);
  };

  return (
    <div className="auth-screen" data-testid="auth-screen">
      <div className="auth-card">
        <div className="auth-logo">17</div>
        <h1 className="auth-title">Agente 17</h1>
        <p className="auth-subtitle">Mega Leilao Qualidade Total</p>
        <form onSubmit={handleSubmit} className="auth-form">
          {!isLogin && (
            <input value={name} onChange={e => setName(e.target.value)} placeholder="Nome completo"
              className="auth-input" data-testid="auth-name" />
          )}
          <input type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="Email"
            className="auth-input" required data-testid="auth-email" />
          <input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Senha"
            className="auth-input" required data-testid="auth-password" />
          {error && <div className="auth-error" data-testid="auth-error">{error}</div>}
          <button type="submit" className="auth-submit" disabled={loading} data-testid="auth-submit">
            {loading ? <Loader2 size={16} className="spin" /> : (isLogin ? 'Entrar' : 'Cadastrar')}
          </button>
        </form>
        <button className="auth-toggle" onClick={() => { setIsLogin(!isLogin); setError(''); }} data-testid="auth-toggle">
          {isLogin ? 'Criar uma conta' : 'Ja tenho conta'}
        </button>
      </div>
    </div>
  );
}
