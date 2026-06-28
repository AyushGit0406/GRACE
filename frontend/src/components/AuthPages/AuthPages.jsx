import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { BrainCircuit, Eye, EyeOff, Loader } from 'lucide-react';
import { authAPI } from '../../api';
import { useAuthStore } from '../../store';
import './AuthPages.css';

// ── Login ──────────────────────────────────────────────────────────
export function Login() {
  const [email, setEmail]       = useState('');
  const [password, setPassword] = useState('');
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState('');

  const setAuth    = useAuthStore((s) => s.setAuth);
  const navigate   = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await authAPI.login(email, password);
      setAuth(res.data.access_token, null);
      const me = await authAPI.me();
      setAuth(res.data.access_token, me.data);
      navigate('/');
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      title="Welcome back"
      sub="Sign in to continue with GRACE"
      footer={<>Don't have an account? <Link to="/register">Sign up</Link></>}
      onSubmit={handleSubmit}
      error={error}
      loading={loading}
      submitLabel="Sign In"
    >
      <div className="form-group">
        <label>Email</label>
        <input
          className="input"
          type="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          autoFocus
        />
      </div>

      <div className="form-group">
        <label>Password</label>
        <div className="password-wrap">
          <input
            className="input"
            type={showPass ? 'text' : 'password'}
            placeholder="Your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          <button
            type="button"
            className="pass-toggle"
            onClick={() => setShowPass(!showPass)}
          >
            {showPass ? <EyeOff size={15} /> : <Eye size={15} />}
          </button>
        </div>
      </div>
    </AuthLayout>
  );
}

// ── Register ──────────────────────────────────────────────────────
export function Register() {
  const [username, setUsername] = useState('');
  const [email, setEmail]       = useState('');
  const [password, setPassword] = useState('');
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState('');

  const setAuth  = useAuthStore((s) => s.setAuth);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await authAPI.register(username, email, password);
      setAuth(res.data.access_token, null);
      const me = await authAPI.me();
      setAuth(res.data.access_token, me.data);
      navigate('/');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      title="Create account"
      sub="Start reasoning with GRACE"
      footer={<>Already have an account? <Link to="/login">Sign in</Link></>}
      onSubmit={handleSubmit}
      error={error}
      loading={loading}
      submitLabel="Create Account"
    >
      <div className="form-group">
        <label>Username</label>
        <input
          className="input"
          type="text"
          placeholder="ayush_dev"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
          autoFocus
        />
      </div>

      <div className="form-group">
        <label>Email</label>
        <input
          className="input"
          type="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
      </div>

      <div className="form-group">
        <label>Password</label>
        <div className="password-wrap">
          <input
            className="input"
            type={showPass ? 'text' : 'password'}
            placeholder="Strong password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          <button
            type="button"
            className="pass-toggle"
            onClick={() => setShowPass(!showPass)}
          >
            {showPass ? <EyeOff size={15} /> : <Eye size={15} />}
          </button>
        </div>
      </div>
    </AuthLayout>
  );
}

// ── Shared layout for both auth pages ─────────────────────────────
function AuthLayout({ title, sub, footer, onSubmit, error, loading, submitLabel, children }) {
  return (
    <div className="auth-page">
      {/* Background gradient orbs */}
      <div className="auth-orb orb-1" />
      <div className="auth-orb orb-2" />

      <div className="auth-card">
        {/* Logo */}
        <div className="auth-logo">
          <BrainCircuit size={28} />
        </div>

        <h1 className="auth-title">{title}</h1>
        <p className="auth-sub">{sub}</p>

        {error && <div className="auth-error">{error}</div>}

        <form className="auth-form" onSubmit={onSubmit}>
          {children}

          <button
            type="submit"
            className="btn btn-primary auth-submit"
            disabled={loading}
          >
            {loading ? (
              <><Loader size={15} className="spin" /> Processing…</>
            ) : (
              submitLabel
            )}
          </button>
        </form>

        <p className="auth-footer">{footer}</p>
      </div>
    </div>
  );
}
