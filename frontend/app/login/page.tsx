'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import BrandMark from '@/components/BrandMark';
import DoctorIllustration from '@/components/DoctorIllustration';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://192.168.101.218:8011';

function decodeJwtPayload(token: string) {
  const [, payload] = token.split('.');
  if (!payload) {
    throw new Error('Invalid JWT payload');
  }

  const normalizedPayload = payload.replace(/-/g, '+').replace(/_/g, '/');
  const paddedPayload = normalizedPayload.padEnd(
    normalizedPayload.length + ((4 - normalizedPayload.length % 4) % 4),
    '='
  );

  return JSON.parse(atob(paddedPayload));
}

function getErrorMessage(error: unknown) {
  if (error instanceof Error) {
    return error.message;
  }
  return '登录失败';
}

export default function LoginPage() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('token');
      if (token) {
        router.push('/chat');
      }
    }
  }, [router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const res = await fetch(`${API_URL}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || '登录失败');
      }

      if (typeof window !== 'undefined') {
        localStorage.setItem('token', data.access_token);
        localStorage.removeItem('user_id');

        try {
          const tokenPayload = decodeJwtPayload(data.access_token);
          if (tokenPayload?.sub) {
            localStorage.setItem('user_id', String(tokenPayload.sub));
          }
        } catch (decodeError) {
          console.warn('JWT payload decode failed:', decodeError);
        }
      }
      router.push('/chat');
    } catch (err: unknown) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="relative flex h-screen items-center justify-center overflow-hidden px-4 py-4 sm:px-6">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(249,115,22,0.10),transparent_34%),radial-gradient(circle_at_bottom_right,rgba(59,130,246,0.10),transparent_34%)]" />

      <div className="relative flex h-full w-full max-w-[430px] items-center justify-center">
        <section className="flex max-h-full w-full flex-col overflow-hidden rounded-[36px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.90),rgba(248,250,252,0.82))] px-6 py-5 shadow-[0_28px_80px_rgba(148,163,184,0.18)] backdrop-blur-xl sm:px-7">
          <div className="mb-3 shrink-0">
            <BrandMark compact className="justify-center" />
          </div>

          <div className="mb-3 flex shrink-0 justify-center">
            <DoctorIllustration className="max-w-[210px]" />
          </div>

          <div className="mb-4 shrink-0 text-center">
            <h1 className="text-[28px] font-semibold tracking-tight text-slate-900">保利智能导诊</h1>
            <p className="mt-1 text-sm text-slate-500">内部知识与项目分工问答系统</p>
          </div>

          <form onSubmit={handleSubmit} className="shrink-0 space-y-3.5">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">用户名</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-slate-800 outline-none transition focus:border-amber-300 focus:bg-white focus:ring-4 focus:ring-amber-100"
                placeholder="请输入用户名"
                required
              />
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">密码</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-slate-800 outline-none transition focus:border-amber-300 focus:bg-white focus:ring-4 focus:ring-amber-100"
                placeholder="请输入密码"
                required
              />
            </div>

            {error && (
              <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center rounded-2xl bg-[linear-gradient(135deg,#0f172a,#334155)] px-4 py-3.5 text-sm font-semibold text-white shadow-[0_18px_40px_rgba(15,23,42,0.16)] transition hover:translate-y-[-1px] hover:shadow-[0_20px_42px_rgba(15,23,42,0.18)] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? '登录中...' : '登录'}
            </button>
          </form>

          <div className="mt-4 shrink-0 text-center text-xs leading-5 text-slate-400">
            <div>账号为用户名，密码为123。</div>
            <div>无权限请联系郑栋峰。</div>
          </div>
        </section>
      </div>
    </main>
  );
}
