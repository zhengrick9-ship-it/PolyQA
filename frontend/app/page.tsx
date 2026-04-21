import Link from 'next/link';
import BrandMark from '@/components/BrandMark';
import DoctorIllustration from '@/components/DoctorIllustration';

export default function Home() {
  return (
    <main className="relative min-h-screen overflow-hidden px-6 py-8 md:px-10 md:py-10">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,rgba(249,115,22,0.10),transparent_32%),radial-gradient(circle_at_bottom_right,rgba(59,130,246,0.10),transparent_35%)]" />
      <div className="relative mx-auto flex min-h-[calc(100vh-2rem)] max-w-7xl items-center">
        <div className="grid w-full gap-6 lg:grid-cols-[1.08fr_0.92fr]">
          <section className="rounded-[38px] border border-white/70 bg-[linear-gradient(180deg,rgba(255,255,255,0.82),rgba(248,250,252,0.72))] px-7 py-8 shadow-[0_30px_80px_rgba(148,163,184,0.16)] backdrop-blur-xl md:px-10 md:py-10">
            <BrandMark subtitle="内部问答" />
            <h1 className="mt-8 max-w-3xl text-4xl font-semibold tracking-tight text-slate-900 md:text-6xl">
              保利智能导诊
            </h1>

            <div className="mt-6 space-y-3 text-base text-slate-600 md:text-lg">
              <p>内部问答</p>
              <p>查询分工</p>
              <p>任务待办</p>
            </div>

            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/login"
                className="rounded-2xl bg-[linear-gradient(135deg,#0f172a,#334155)] px-6 py-3.5 text-sm font-semibold text-white shadow-[0_18px_40px_rgba(15,23,42,0.16)] transition hover:translate-y-[-1px]"
              >
                登录系统
              </Link>
            </div>
          </section>

          <section className="grid gap-4">
            <div className="flex items-center justify-center rounded-[30px] border border-white/70 bg-[linear-gradient(180deg,rgba(255,255,255,0.88),rgba(248,250,252,0.80))] p-6 shadow-[0_24px_60px_rgba(148,163,184,0.14)]">
              <DoctorIllustration />
            </div>

            <div className="rounded-[30px] border border-white/70 bg-[linear-gradient(180deg,rgba(15,23,42,0.92),rgba(30,41,59,0.88))] p-6 text-white shadow-[0_28px_70px_rgba(15,23,42,0.24)]">
              <div className="text-[11px] uppercase tracking-[0.2em] text-amber-200/80">可查询内容</div>
              <ul className="mt-4 space-y-3 text-sm leading-7 text-slate-200">
                <li>内部问答</li>
                <li>查询分工</li>
                <li>任务待办</li>
              </ul>
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}
