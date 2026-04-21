'use client';

import { useState, useEffect, useRef, type JSX } from 'react';
import { useRouter } from 'next/navigation';
import BrandMark from '@/components/BrandMark';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://192.168.101.218:8011';

interface Message {
  id: number;
  role: string;
  content: string;
  source_files?: string[] | null;
  created_at: string;
}

interface Session {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

// 判断表格列的类型，用于设置合适的宽度
function getColumnStyle(columnIndex: number, totalColumns: number, headerCell: string) {
  const header = headerCell.trim();

  // 负责人/责任人列
  if (header.includes('负责人') || header.includes('责任人')) {
    return { width: '128px', nowrap: true, className: 'font-semibold text-slate-900' };
  }

  // 截止时间列
  if (header.includes('截止') || header.includes('时间') || header.includes('日期')) {
    return { width: '124px', nowrap: true, className: 'font-mono text-slate-500' };
  }

  // 任务/事项列
  if (header.includes('任务') || header.includes('事项') || header.includes('工作')) {
    return { minWidth: '200px', maxWidth: '35%', nowrap: false, className: '' };
  }

  // 进展/进度列 - 允许换行，占据剩余空间
  if (header.includes('进展') || header.includes('进度') || header.includes('状态')) {
    return { nowrap: false, className: 'align-top text-slate-600' };
  }

  // 默认：允许换行
  return { nowrap: false, className: '' };
}

// 解析 markdown 内容为 React 元素（支持表格、列表、加粗等）
function renderMarkdownContent(content: string) {
  const lines = content.split('\n');
  const elements: JSX.Element[] = [];
  let inTable = false;
  let tableRows: string[][] = [];
  let tableIndex = 0;
  let inList = false;
  let listItems: JSX.Element[] = [];

  const flushList = () => {
    if (inList && listItems.length > 0) {
      elements.push(
        <ul key={`list-${tableIndex++}`} className="ml-1 list-disc space-y-1.5 pl-5 text-[15px] leading-7 text-slate-700">
          {listItems}
        </ul>
      );
      listItems = [];
      inList = false;
    }
  };

  lines.forEach((line, lineIndex) => {
    // 检测表格行
    if (line.trim().startsWith('|') && line.trim().endsWith('|')) {
      flushList();
      if (!inTable) {
        inTable = true;
        tableRows = [];
      }
      if (!/^\|\s*[-:]+\s*(\|\s*[-:]+\s*)*\|$/.test(line)) {
        const cells = line.split('|').filter((_, i, arr) => i !== 0 && i !== arr.length - 1);
        tableRows.push(cells.map(cell => cell.trim()));
      }
    } else if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
      // 检测列表项
      inTable = false;
      if (!inList) {
        inList = true;
        listItems = [];
      }
      const itemText = line.trim().slice(2);
      listItems.push(
        <li key={lineIndex} className="text-[15px] leading-7">
          <span dangerouslySetInnerHTML={{
            __html: itemText
              .replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-slate-950">$1</strong>')
              .replace(/`(.+?)`/g, '<code class="rounded-md bg-slate-100 px-1.5 py-0.5 text-[0.92em] font-medium text-slate-700">$1</code>')
          }} />
        </li>
      );
    } else if (line.match(/^#+\s/)) {
      // 检测标题
      flushList();
      inTable = false;
      const level = line.match(/^#+/)?.[0].length || 1;
      const titleText = line.replace(/^#+\s/, '');
      const TitleTag = `h${Math.min(level, 3)}` as keyof JSX.IntrinsicElements;
      elements.push(
        <TitleTag key={lineIndex} className="mt-4 text-[17px] font-semibold tracking-tight text-slate-900 first:mt-0">
          <span dangerouslySetInnerHTML={{
            __html: titleText.replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-slate-950">$1</strong>')
          }} />
        </TitleTag>
      );
    } else {
      flushList();
      // 结束表格
      if (inTable && tableRows.length > 0) {
        const headers = tableRows[0];
        elements.push(
          <div key={`table-${tableIndex}`} className="my-3 overflow-x-auto rounded-[22px] border border-slate-200/80 bg-white/96 shadow-[0_10px_35px_rgba(15,23,42,0.06)]">
            <table className="w-full border-collapse text-[14px] text-slate-700">
              <colgroup>
                {headers.map((_, i) => {
                  const style = getColumnStyle(i, headers.length, headers[i]);
                  if (style.width) {
                    return <col key={i} style={{ width: style.width }} />;
                  }
                  if (style.minWidth) {
                    return <col key={i} style={{ minWidth: style.minWidth, maxWidth: style.maxWidth }} />;
                  }
                  return <col key={i} />;
                })}
              </colgroup>
              <thead>
                <tr className="bg-slate-100/90">
                  {headers.map((cell, i) => (
                    <th
                      key={i}
                      className="border-b border-slate-200/80 px-5 py-3 text-left text-[13px] font-semibold tracking-[0.02em] text-slate-600 first:rounded-tl-[22px] last:rounded-tr-[22px]"
                    >
                      {cell}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {tableRows.slice(1).map((row, rowIndex) => (
                  <tr
                    key={rowIndex}
                    className="transition-colors hover:bg-slate-50/90"
                  >
                    {row.map((cell, cellIndex) => {
                      const colStyle = getColumnStyle(cellIndex, row.length, headers[cellIndex]);
                      return (
                        <td
                          key={cellIndex}
                          className={`px-5 py-3 text-[14px] leading-6 text-slate-700 first:pl-5 last:pr-5 align-top ${
                            colStyle.nowrap ? 'whitespace-nowrap' : ''
                          } ${colStyle.className || ''}`}
                        >
                          {cell}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
        tableIndex++;
        inTable = false;
        tableRows = [];
      }

      // 渲染普通文本行
      if (line.trim()) {
        const formattedLine = line
          .replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-slate-950">$1</strong>')
          .replace(/`(.+?)`/g, '<code class="rounded-md bg-slate-100 px-1.5 py-0.5 text-[0.92em] font-medium text-slate-700">$1</code>');

        elements.push(
          <p key={lineIndex} className="text-[15px] leading-7 text-slate-700" dangerouslySetInnerHTML={{ __html: formattedLine }} />
        );
      } else {
        elements.push(<div key={lineIndex} className="h-2.5" />);
      }
    }
  });

  flushList();

  // 处理末尾的表格
  if (inTable && tableRows.length > 0) {
    const headers = tableRows[0];
    elements.push(
      <div key={`table-${tableIndex}`} className="my-3 overflow-x-auto rounded-[22px] border border-slate-200/80 bg-white/96 shadow-[0_10px_35px_rgba(15,23,42,0.06)]">
        <table className="w-full border-collapse text-[14px] text-slate-700">
          <colgroup>
            {headers.map((_, i) => {
              const style = getColumnStyle(i, headers.length, headers[i]);
              if (style.width) {
                return <col key={i} style={{ width: style.width }} />;
              }
              if (style.minWidth) {
                return <col key={i} style={{ minWidth: style.minWidth, maxWidth: style.maxWidth }} />;
              }
              return <col key={i} />;
            })}
          </colgroup>
          <thead>
            <tr className="bg-slate-100/90">
              {headers.map((cell, i) => (
                <th
                  key={i}
                  className="border-b border-slate-200/80 px-5 py-3 text-left text-[13px] font-semibold tracking-[0.02em] text-slate-600 first:rounded-tl-[22px] last:rounded-tr-[22px]"
                >
                  {cell}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {tableRows.slice(1).map((row, rowIndex) => (
              <tr
                key={rowIndex}
                className="transition-colors hover:bg-slate-50/90"
              >
                {row.map((cell, cellIndex) => {
                  const colStyle = getColumnStyle(cellIndex, row.length, headers[cellIndex]);
                  return (
                    <td
                      key={cellIndex}
                      className={`px-5 py-3 text-[14px] leading-6 text-slate-700 first:pl-5 last:pr-5 align-top ${
                        colStyle.nowrap ? 'whitespace-nowrap' : ''
                      } ${colStyle.className || ''}`}
                    >
                      {cell}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  return elements;
}

export default function ChatPage() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [currentSession, setCurrentSession] = useState<Session | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [deletingSession, setDeletingSession] = useState<number | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const currentSessionRef = useRef<Session | null>(null);
  const router = useRouter();

  const getToken = () => {
    if (typeof window !== 'undefined') {
      return localStorage.getItem('token')?.trim() || null;
    }
    return null;
  };

  const clearAuthStorage = () => {
    if (typeof window === 'undefined') {
      return;
    }
    localStorage.removeItem('token');
    localStorage.removeItem('user_id');
  };

  const [isClient, setIsClient] = useState(false);
  const [isAdmin, setIsAdmin] = useState(false);
  const [authReady, setAuthReady] = useState(false);

  const checkAdminStatus = async () => {
    const token = getToken();
    if (!token) return;
    try {
      const res = await fetch(`${API_URL}/api/auth/me`, {
        headers: { 'Authorization': `Bearer ${token}` },
      });
      if (res.ok) {
        const user = await res.json();
        setIsAdmin(user.is_admin === true);
      }
    } catch (err) {
      console.error('检查管理员状态失败:', err);
    }
  };

  const loadSessions = async () => {
    const token = getToken();
    if (!token) {
      router.push('/login');
      return;
    }
    try {
      const res = await fetch(`${API_URL}/api/chat/sessions`, {
        headers: { 'Authorization': `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        console.log('加载会话数据:', data);
        setSessions(data);
        if (data.length > 0 && !currentSession) {
          loadSession(data[0].id);
        } else if (data.length === 0) {
          // 新用户没有会话，自动创建一个
          console.log('新用户，自动创建会话');
          createNewSession();
        }
      }
    } catch (err) {
      console.error('加载会话失败:', err);
    }
  };

  const loadSession = async (sessionId: number) => {
    const token = getToken();
    if (!token) return;
    try {
      const res = await fetch(`${API_URL}/api/chat/sessions/${sessionId}`, {
        headers: { 'Authorization': `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setCurrentSession(data);
        setMessages(data.messages || []);
      }
    } catch (err) {
      console.error('加载消息失败:', err);
    }
  };

  const createNewSession = async (title = '新会话') => {
    console.log('创建新会话...');
    const token = getToken();
    if (!token) {
      console.error('未找到 token');
      alert('请先重新登录');
      return null;
    }
    try {
      const res = await fetch(`${API_URL}/api/chat/sessions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({ title }),
      });
      console.log('创建会话响应状态:', res.status);
      const data = await res.json();
      if (res.ok) {
        console.log('创建会话成功:', data);
        setSessions((prev) => [data, ...prev.filter((session) => session.id !== data.id)]);
        // 直接设置 ref 和 state，避免异步更新的竞态条件
        currentSessionRef.current = data;
        setCurrentSession(data);
        await loadSession(data.id);  // 加载消息（新会话为空）
        return data;
      } else {
        console.error('创建会话失败:', data);
        alert(`创建会话失败：${data.detail || '未知错误'}`);
        return null;
      }
    } catch (err) {
      console.error('创建会话异常:', err);
      alert(`创建会话异常：${err}`);
      return null;
    }
  };

  const deleteSession = async (sessionId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm('确定要删除这个会话吗？')) {
      return;
    }
    setDeletingSession(sessionId);
    const token = getToken();
    if (!token) {
      alert('请先重新登录');
      setDeletingSession(null);
      return;
    }
    try {
      const res = await fetch(`${API_URL}/api/chat/sessions/${sessionId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });
      if (res.ok) {
        // 从列表中移除
        setSessions(sessions.filter(s => s.id !== sessionId));
        // 如果删除的是当前会话，清空当前会话
        if (currentSession?.id === sessionId) {
          setCurrentSession(null);
          setMessages([]);
        }
      } else {
        const error = await res.json();
        alert(`删除失败：${error.detail || '未知错误'}`);
      }
    } catch (err) {
      console.error('删除会话异常:', err);
      alert('删除会话异常');
    } finally {
      setDeletingSession(null);
    }
  };

  const sendMessage = async () => {
    console.log('发送消息:', input, 'currentSession:', currentSession);
    if (!input.trim()) {
      console.log('消息为空，跳过');
      return;
    }

    // 修复 #1: 没有会话时自动创建
    let sessionToUse = currentSession;
    if (!sessionToUse) {
      console.log('没有当前会话，自动创建新会话');
      const newSession = await createNewSession();
      sessionToUse = newSession;  // 直接使用返回的 session 数据
      if (!sessionToUse) {
        console.log('创建会话失败');
        alert('创建会话失败，请稍后重试');
        return;
      }
    }

    if (loading) {
      console.log('正在发送中，跳过');
      return;
    }
    const userMessage = input.trim();
    setInput('');
    setLoading(true);

    // 记录这是否是对话的第一条消息（用于更新标题）
    const isFirstMessage = messages.length === 0;

    const newMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: userMessage,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, newMessage]);
    try {
      const token = getToken();
      if (!token) {
        console.log('未找到 token');
        return;
      }
      const res = await fetch(`${API_URL}/api/chat/send`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          session_id: sessionToUse.id,
          message: userMessage,
        }),
      });
      console.log('发送消息响应状态:', res.status);
      if (res.ok) {
        const data = await res.json();
        // Add AI response and update title if first message
        setMessages((prev) => {
          if (isFirstMessage) {
            const updatedSession = { ...sessionToUse, title: userMessage.slice(0, 30) };
            setCurrentSession(updatedSession);
            setSessions((prevSessions) => {
              const rest = prevSessions.filter((session) => session.id !== updatedSession.id);
              return [updatedSession, ...rest];
            });
            loadSessions();
          }
          return [...prev, data.message];
        });
      } else {
        const error = await res.json();
        setMessages((prev) => [...prev, {
          id: Date.now() + 1,
          role: 'assistant',
          content: `错误：${error.detail}`,
          created_at: new Date().toISOString(),
        }]);
      }
    } catch (err) {
      console.error('发送消息失败:', err);
      setMessages((prev) => [...prev, {
        id: Date.now() + 1,
        role: 'assistant',
        content: '发送失败，请检查网络连接',
        created_at: new Date().toISOString(),
      }]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Keep sessionRef in sync with currentSession state
  useEffect(() => {
    currentSessionRef.current = currentSession;
  }, [currentSession]);

  // 确保在客户端初始化后才加载数据
  useEffect(() => {
    setIsClient(true);
    const token = getToken();
    if (!token) {
      clearAuthStorage();
      setAuthReady(true);
      router.replace('/login');
      return;
    }
    setAuthReady(true);
    loadSessions();
    checkAdminStatus();
  }, [router]);

  if (!isClient || !authReady || !getToken()) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[radial-gradient(circle_at_top,#f8ede3_0%,#f4f1ea_42%,#edf2f7_100%)]">
        <div className="rounded-full border border-white/80 bg-white/80 px-5 py-2 text-sm text-slate-500 shadow-sm">
          正在加载保利智能导诊...
        </div>
      </div>
    );
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="flex h-screen overflow-hidden bg-[radial-gradient(circle_at_top_left,#f7e7d7_0%,#f6f0e8_32%,#edf3f7_72%,#e8eef4_100%)] text-slate-900">
      {sidebarOpen && (
        <aside className="sticky top-0 hidden h-screen w-72 shrink-0 border-r border-white/20 bg-[linear-gradient(180deg,rgba(15,23,42,0.96),rgba(30,41,59,0.92))] text-white shadow-2xl lg:flex lg:flex-col">
          <div className="border-b border-white/10 p-4">
            <BrandMark
              subtitle="文档问答工作台"
              className="mb-4 [&_.text-slate-400]:text-slate-300 [&_.text-slate-500]:text-slate-300 [&_.text-slate-900]:text-white"
            />
            <button
              type="button"
              onClick={() => {
                void createNewSession();
              }}
              className="w-full rounded-2xl bg-amber-300 py-3 px-4 text-sm font-semibold text-slate-900 transition hover:bg-amber-200 flex items-center justify-center gap-2"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
              </svg>
              新对话
            </button>
          </div>
          <div className="flex-1 overflow-y-auto py-3">
            {sessions.map((session) => (
              <div
                key={session.id}
                className={`group mx-3 mb-2 flex items-center gap-2 rounded-2xl border px-3 py-3 ${
                  currentSession?.id === session.id
                    ? 'border-amber-200/40 bg-white/12 shadow-[0_12px_28px_rgba(15,23,42,0.18)]'
                    : 'border-white/5 bg-white/[0.04] hover:border-white/10 hover:bg-white/[0.08]'
                }`}
              >
                <button
                  onClick={() => loadSession(session.id)}
                  className="min-w-0 flex-1 text-left truncate"
                >
                  <div className="truncate text-sm font-medium text-white">{session.title}</div>
                  <div className="mt-1 text-xs text-slate-400">
                    {new Date(session.updated_at).toLocaleDateString('zh-CN')}
                  </div>
                </button>
                <button
                  onClick={(e) => deleteSession(session.id, e)}
                  disabled={deletingSession === session.id}
                  className="rounded-xl p-2 text-slate-400 transition hover:bg-white/10 hover:text-rose-300 opacity-0 group-hover:opacity-100"
                  title="删除会话"
                >
                  {deletingSession === session.id ? (
                    <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                  ) : (
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  )}
                </button>
              </div>
            ))}
          </div>
        </aside>
      )}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden p-4 md:p-6">
        <div className="mb-4 shrink-0 rounded-[28px] border border-white/70 bg-white/72 px-4 py-4 shadow-[0_20px_50px_rgba(148,163,184,0.14)] backdrop-blur md:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center">
              <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="rounded-2xl border border-slate-200/70 bg-white/80 p-2.5 text-slate-600 transition hover:bg-slate-50 lg:hidden"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                </svg>
              </button>
              <div className="ml-3">
                <div className="text-[11px] uppercase tracking-[0.24em] text-slate-400">当前对话</div>
                <span className="mt-1 block text-xl font-semibold tracking-tight text-slate-900">
                  {currentSession?.title || '保利智能导诊'}
                </span>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <div className="hidden rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 sm:block">
                文档直读模式
              </div>
              {isAdmin && (
                <button
                  onClick={() => router.push('/admin')}
                  className="rounded-2xl border border-sky-200 bg-sky-50 px-3.5 py-2 text-sm font-medium text-sky-700 transition hover:bg-sky-100 flex items-center gap-1.5"
                  title="系统管理"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                  <span className="hidden sm:inline">系统管理</span>
                </button>
              )}
              <button
                onClick={() => {
                  clearAuthStorage();
                  router.push('/login');
                }}
                className="rounded-2xl border border-slate-200 bg-white/80 px-3.5 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50 flex items-center gap-1.5"
                title="退出登录"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                </svg>
              </button>
            </div>
          </div>
        </div>
        <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-[34px] border border-white/70 bg-white/58 shadow-[0_25px_60px_rgba(148,163,184,0.18)] backdrop-blur-xl">
          <div className="flex-1 overflow-y-auto px-4 py-5 md:px-7 md:py-7">
            {messages.length === 0 ? (
              <div className="flex h-full items-center justify-center">
                <div className="flex max-w-xl flex-col items-center justify-center rounded-[30px] border border-white/80 bg-[linear-gradient(180deg,rgba(255,255,255,0.96),rgba(250,250,249,0.85))] px-7 py-8 text-center shadow-[0_24px_60px_rgba(148,163,184,0.12)]">
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-[linear-gradient(135deg,#0f172a,#334155)] text-white shadow-lg">
                    <svg className="h-8 w-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                    </svg>
                  </div>
                  <h2 className="mt-5 text-2xl font-semibold tracking-tight text-slate-900">开始一轮新查询</h2>
                  <p className="mt-3 text-[15px] leading-7 text-slate-600">
                    可以直接问项目分工、负责人和待办工作。
                  </p>
                  <div className="mt-5 space-y-2 text-sm leading-7 text-slate-500">
                    <div>例如：花照天珺的税务是谁</div>
                    <div>本月财务运营的待办工作有哪些</div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="mx-auto flex w-full max-w-[940px] flex-col gap-4">
                {messages.map((msg) => (
                  <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    {msg.role === 'user' ? (
                      <div className="max-w-[76%] rounded-[24px] border border-slate-200 bg-[linear-gradient(180deg,#fafafa,#f1f5f9)] px-5 py-4 text-[15px] leading-7 text-slate-800 shadow-[0_8px_24px_rgba(148,163,184,0.10)]">
                        <div>{msg.content}</div>
                      </div>
                    ) : (
                      <div className="w-full max-w-[860px] px-2 py-1 md:px-3">
                        <div className="max-w-none text-slate-800">
                          {renderMarkdownContent(msg.content)}
                        </div>

                        {msg.source_files && msg.source_files.length > 0 && (
                          <div className="mt-4 pt-3">
                            <div className="flex flex-wrap gap-2">
                              {msg.source_files.map((file) => (
                                <span
                                  key={file}
                                  className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs text-slate-500"
                                >
                                  {file}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ))}
                <div ref={messagesEndRef} />
              </div>
            )}
          </div>
          <div className="border-t border-white/60 px-4 py-4 md:px-7 md:py-5">
            <div className="mx-auto max-w-[940px] rounded-[28px] border border-slate-200/70 bg-white/92 p-3 shadow-[0_12px_36px_rgba(148,163,184,0.12)]">
              <div className="mb-2 flex items-center justify-between px-2">
                <div className="text-[11px] uppercase tracking-[0.22em] text-slate-400">输入问题</div>
                <div className="text-xs text-slate-400">{loading ? '整理中...' : 'Enter 发送，Shift+Enter 换行'}</div>
              </div>
              <div className="flex items-end gap-3 rounded-[24px] bg-slate-50 px-4 py-3">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="例如：花照天珺的税务是谁 / 本月财务运营的待办工作有哪些"
                  className="max-h-36 min-h-[28px] flex-1 resize-none border-0 bg-transparent text-[15px] leading-7 text-slate-800 placeholder:text-slate-400 focus:outline-none"
                  rows={1}
                  style={{ minHeight: '24px' }}
                />
                <button
                  type="button"
                  onClick={sendMessage}
                  disabled={loading || !input.trim()}
                  className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[linear-gradient(135deg,#c2410c,#f59e0b)] text-white shadow-[0_14px_30px_rgba(194,65,12,0.24)] transition hover:scale-[1.02] disabled:cursor-not-allowed disabled:opacity-45 disabled:shadow-none"
                >
                  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 12h14M12 5l7 7-7 7" />
                  </svg>
                </button>
              </div>
              <p className="mt-3 text-center text-xs text-slate-400">
                保利智能导诊仅基于当前已加载文档作答，请对重要信息再做核实。
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
