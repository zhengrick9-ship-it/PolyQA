'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';

const DEFAULT_API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://192.168.101.218:8011';

interface User {
  id: number;
  username: string;
  display_name?: string | null;
  is_active: boolean;
  is_admin: boolean;
  allowed_dirs: string[] | null;
  created_at: string;
}

interface AuditLog {
  id: number;
  operator_id: number;
  action: string;
  target_user_id: number | null;
  target_username: string | null;
  details: string | null;
  created_at: string;
}

interface DocumentEntry {
  path: string;
  name: string;
  type: string;
}

export default function AdminPage() {
  const router = useRouter();
  const [users, setUsers] = useState<User[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'users' | 'logs'>('users');
  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [token, setToken] = useState<string>('');
  const [availableDocs, setAvailableDocs] = useState<DocumentEntry[]>([]);

  const getStoredToken = () => {
    if (typeof window === 'undefined') {
      return '';
    }
    return localStorage.getItem('token')?.trim() || '';
  };

  const clearAuthStorage = () => {
    if (typeof window === 'undefined') {
      return;
    }
    localStorage.removeItem('token');
    localStorage.removeItem('user_id');
  };

  const formatDocumentLabels = (paths: string[] | null) => {
    if (!paths || paths.length === 0) {
      return '-';
    }
    return paths
      .map((item) => item.split(/[/\\]/).pop() || item)
      .join('，');
  };

  // 获取当前用户信息
  const getCurrentUser = async (authToken: string) => {
    if (!authToken) {
      router.push('/login');
      return null;
    }
    try {
      const res = await fetch(`${DEFAULT_API_URL}/api/auth/me`, {
        headers: { 'Authorization': `Bearer ${authToken}` },
      });
      if (!res.ok) {
        clearAuthStorage();
        router.push('/login');
        return null;
      }
      const user = await res.json();
      if (!user.is_admin) {
        alert('需要管理员权限');
        router.push('/chat');
        return null;
      }
      setToken(authToken);
      return user;
    } catch {
      router.push('/login');
      return null;
    }
  };

  // 加载可用目录列表
  const loadAvailableDocs = async (authToken?: string) => {
    const currentToken = authToken || getStoredToken();
    if (!currentToken) return;

    try {
      const res = await fetch(`${DEFAULT_API_URL}/api/admin/directories`, {
        headers: { 'Authorization': `Bearer ${currentToken}` },
      });
      if (res.ok) {
        const data = await res.json();
        setAvailableDocs(data.directories || []);
      }
    } catch (err) {
      console.error('加载文档列表失败:', err);
    }
  };

  // 加载用户列表
  const loadUsers = async (authToken?: string) => {
    const currentToken = authToken || getStoredToken();
    if (!currentToken) {
      console.error('加载用户失败：未找到 token');
      router.push('/login');
      return;
    }

    try {
      console.log('Loading users with token:', `${currentToken.substring(0, 20)}...`);
      const res = await fetch(`${DEFAULT_API_URL}/api/admin/users`, {
        headers: { 'Authorization': `Bearer ${currentToken}` },
      });
      console.log('Users API response status:', res.status);
      if (res.ok) {
        const data = await res.json();
        console.log('Users data:', data);
        setUsers(data);
      } else {
        if (res.status === 401 || res.status === 403) {
          clearAuthStorage();
          router.push('/login');
          return;
        }
        console.error('Users API error:', await res.text());
      }
    } catch (err) {
      console.error('加载用户失败:', err);
    }
  };

  // 加载审计日志
  const loadAuditLogs = async (authToken?: string) => {
    const currentToken = authToken || getStoredToken();
    if (!currentToken) {
      return;
    }

    try {
      const res = await fetch(`${DEFAULT_API_URL}/api/admin/audit-logs`, {
        headers: { 'Authorization': `Bearer ${currentToken}` },
      });
      if (res.ok) {
        const data = await res.json();
        setAuditLogs(data);
      } else if (res.status === 401 || res.status === 403) {
        clearAuthStorage();
        router.push('/login');
      }
    } catch (err) {
      console.error('加载审计日志失败:', err);
    }
  };

  useEffect(() => {
    const init = async () => {
      const storedToken = getStoredToken();
      const user = await getCurrentUser(storedToken);
      if (user) {
        await loadUsers(storedToken);
        await loadAvailableDocs(storedToken);
      }
      setLoading(false);
    };
    init();
  }, []);

  // 切换标签页
  useEffect(() => {
    if (activeTab === 'logs' && token) {
      loadAuditLogs();
    }
  }, [activeTab, token]);

  // 创建用户
  const handleCreateUser = async (userData: {
    username: string;
    display_name: string;
    password: string;
    is_admin: boolean;
    allowed_dirs: string;
  }) => {
    try {
      const res = await fetch(`${DEFAULT_API_URL}/api/admin/users`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          ...userData,
          allowed_dirs: userData.allowed_dirs
            ? userData.allowed_dirs.split(',').map((s: string) => s.trim()).filter((s: string) => s)
            : null,
        }),
      });
      if (res.ok) {
        alert('用户创建成功');
        setShowCreateModal(false);
        loadUsers();
      } else {
        const error = await res.json();
        alert(`创建失败：${error.detail}`);
      }
    } catch {
      alert('创建失败');
    }
  };

  // 更新用户权限
  const handleUpdateUser = async (userId: number, updateData: {
    display_name: string;
    is_admin: boolean;
    allowed_dirs: string;
    is_active: boolean;
  }) => {
    try {
      const res = await fetch(`${DEFAULT_API_URL}/api/admin/users/${userId}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          ...updateData,
          allowed_dirs: updateData.allowed_dirs
            ? updateData.allowed_dirs.split(',').map((s: string) => s.trim()).filter((s: string) => s)
            : null,
        }),
      });
      if (res.ok) {
        alert('权限更新成功');
        setShowEditModal(false);
        loadUsers();
      } else {
        const error = await res.json();
        alert(`更新失败：${error.detail}`);
      }
    } catch {
      alert('更新失败');
    }
  };

  // 删除用户
  const handleDeleteUser = async (userId: number, username: string) => {
    if (!confirm(`确定要删除用户 "${username}" 吗？此操作不可恢复。`)) {
      return;
    }
    try {
      const res = await fetch(`${DEFAULT_API_URL}/api/admin/users/${userId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` },
      });
      if (res.ok) {
        alert('用户已删除');
        loadUsers();
      } else {
        const error = await res.json();
        alert(`删除失败：${error.detail}`);
      }
    } catch {
      alert('删除失败');
    }
  };

  // 重置用户密码
  const handleResetPassword = async (userId: number, username: string) => {
    const newPwd = prompt(`重置用户 "${username}" 的密码：`);
    if (!newPwd) return;
    if (newPwd.length < 6) {
      alert('密码长度至少为 6 位');
      return;
    }
    try {
      // 修复：通过 body 传递密码，而不是 URL 参数
      const res = await fetch(`${DEFAULT_API_URL}/api/admin/users/${userId}/reset-password`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({ new_password: newPwd }),
      });
      if (res.ok) {
        alert(`用户 "${username}" 密码已重置为：${newPwd}`);
      } else {
        const error = await res.json();
        alert(`重置失败：${error.detail}`);
      }
    } catch {
      alert('重置失败');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-gray-600">加载中...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 顶部导航 */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <h1 className="text-xl font-semibold text-gray-900">系统管理</h1>
            <div className="flex items-center space-x-4">
              <button
                onClick={() => router.push('/chat')}
                className="text-sm text-gray-600 hover:text-gray-900"
              >
                返回聊天
              </button>
              <button
                onClick={() => {
                  clearAuthStorage();
                  router.push('/login');
                }}
                className="text-sm text-red-600 hover:text-red-700"
              >
                退出登录
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* 标签页 */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="flex space-x-4 mb-6">
          <button
            onClick={() => setActiveTab('users')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              activeTab === 'users'
                ? 'bg-blue-600 text-white'
                : 'bg-white text-gray-700 hover:bg-gray-100'
            }`}
          >
            用户管理
          </button>
          <button
            onClick={() => setActiveTab('logs')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              activeTab === 'logs'
                ? 'bg-blue-600 text-white'
                : 'bg-white text-gray-700 hover:bg-gray-100'
            }`}
          >
            审计日志
          </button>
        </div>

        {/* 用户管理 */}
        {activeTab === 'users' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b flex justify-between items-center">
              <h2 className="text-lg font-semibold text-gray-900">用户列表</h2>
              <button
                onClick={() => setShowCreateModal(true)}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700"
              >
                + 创建用户
              </button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">ID</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">用户名</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">中文名</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">管理员</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">状态</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">可访问文档</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">创建时间</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">操作</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {users.map((user) => (
                    <tr key={user.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 text-sm text-gray-900">{user.id}</td>
                      <td className="px-6 py-4 text-sm font-medium text-gray-900">{user.username}</td>
                      <td className="px-6 py-4 text-sm text-gray-700">{user.display_name || '-'}</td>
                      <td className="px-6 py-4 text-sm">
                        <span className={`px-2 py-1 rounded text-xs ${
                          user.is_admin ? 'bg-red-100 text-red-800' : 'bg-gray-100 text-gray-800'
                        }`}>
                          {user.is_admin ? '管理员' : '用户'}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm">
                        <span className={`px-2 py-1 rounded text-xs ${
                          user.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {user.is_active ? '正常' : '禁用'}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-600">
                        {formatDocumentLabels(user.allowed_dirs)}
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-500">
                        {new Date(user.created_at).toLocaleString('zh-CN')}
                      </td>
                      <td className="px-6 py-4 text-sm space-x-2">
                        <button
                          onClick={() => {
                            setEditingUser(user);
                            setShowEditModal(true);
                          }}
                          className="text-blue-600 hover:text-blue-800"
                        >
                          编辑
                        </button>
                        <button
                          onClick={() => handleResetPassword(user.id, user.username)}
                          className="text-yellow-600 hover:text-yellow-800"
                        >
                          重置密码
                        </button>
                        <button
                          onClick={() => handleDeleteUser(user.id, user.username)}
                          className="text-red-600 hover:text-red-800"
                        >
                          删除
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* 审计日志 */}
        {activeTab === 'logs' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6 border-b">
              <h2 className="text-lg font-semibold text-gray-900">操作审计日志</h2>
              <p className="text-sm text-gray-500 mt-1">记录所有管理员的敏感操作</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">时间</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">操作人 ID</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">操作类型</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">目标用户</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">详情</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {auditLogs.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="px-6 py-8 text-center text-gray-500">
                        暂无审计记录
                      </td>
                    </tr>
                  ) : (
                    auditLogs.map((log) => (
                      <tr key={log.id} className="hover:bg-gray-50">
                        <td className="px-6 py-4 text-sm text-gray-500">
                          {new Date(log.created_at).toLocaleString('zh-CN')}
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-900">{log.operator_id}</td>
                        <td className="px-6 py-4 text-sm">
                          <span className={`px-2 py-1 rounded text-xs ${
                            log.action === 'delete_user' ? 'bg-red-100 text-red-800' :
                            log.action === 'reset_password' ? 'bg-yellow-100 text-yellow-800' :
                            log.action === 'create_user' ? 'bg-green-100 text-green-800' :
                            'bg-blue-100 text-blue-800'
                          }`}>
                            {log.action === 'create_user' && '创建用户'}
                            {log.action === 'delete_user' && '删除用户'}
                            {log.action === 'reset_password' && '重置密码'}
                            {log.action === 'update_permissions' && '权限变更'}
                          </span>
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-900">
                          {log.target_username || '-'}
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-600 font-mono">
                          {log.details || '-'}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      {/* 创建用户弹窗 */}
      {showCreateModal && (
        <CreateUserModal
          onClose={() => setShowCreateModal(false)}
          onSubmit={handleCreateUser}
          availableDocs={availableDocs}
        />
      )}

      {/* 编辑用户弹窗 */}
      {showEditModal && editingUser && (
        <EditUserModal
          user={editingUser}
          onClose={() => {
            setShowEditModal(false);
            setEditingUser(null);
          }}
          onSubmit={(data) => handleUpdateUser(editingUser.id, data)}
          availableDocs={availableDocs}
        />
      )}
    </div>
  );
}

// 文档选择器组件
function DocumentSelector({
  selectedDocs,
  onChange,
  availableDocs
}: {
  selectedDocs: string[];
  onChange: (docs: string[]) => void;
  availableDocs: DocumentEntry[];
}) {
  const toggleDoc = (path: string) => {
    if (selectedDocs.includes(path)) {
      onChange(selectedDocs.filter(d => d !== path));
    } else {
      onChange([...selectedDocs, path]);
    }
  };

  return (
    <div className="border border-gray-300 rounded-lg p-3 bg-white max-h-48 overflow-y-auto">
      {availableDocs.length === 0 ? (
        <p className="text-sm text-gray-500">加载中...</p>
      ) : (
        <div className="space-y-2">
          {availableDocs.map((doc) => (
            <label key={doc.path} className="flex items-center space-x-2 cursor-pointer hover:bg-gray-50 p-1 rounded">
              <input
                type="checkbox"
                checked={selectedDocs.includes(doc.path)}
                onChange={() => toggleDoc(doc.path)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <span className="text-sm text-gray-700">
                <span className={`mr-2 inline-block rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                  doc.type === 'quick' ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-600'
                }`}>
                  {doc.type === 'quick' ? '整理稿' : '源文件'}
                </span>
                {doc.name}
              </span>
              <span className="text-xs text-gray-400 font-mono">{doc.path}</span>
            </label>
          ))}
        </div>
      )}
    </div>
  );
}

// 创建用户弹窗组件
function CreateUserModal({ onClose, onSubmit, availableDocs }: {
  onClose: () => void;
  onSubmit: (data: { username: string; display_name: string; password: string; is_admin: boolean; allowed_dirs: string }) => void;
  availableDocs: DocumentEntry[];
}) {
  const [username, setUsername] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [isAdmin, setIsAdmin] = useState(false);
  const [selectedDocs, setSelectedDocs] = useState<string[]>([]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!username || !password) {
      alert('用户名和密码不能为空');
      return;
    }
    if (password.length < 6) {
      alert('密码长度至少为 6 位');
      return;
    }
    onSubmit({
      username,
      display_name: displayName,
      password,
      is_admin: isAdmin,
      allowed_dirs: selectedDocs.join(',') || null as unknown as string
    });
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 w-full max-w-lg">
        <h3 className="text-lg font-semibold mb-4">创建新用户</h3>
        <form onSubmit={handleSubmit}>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">用户名</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="请输入用户名"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">中文名</label>
              <input
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="例如：郑栋峰"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">密码</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="至少 6 位"
              />
            </div>
            <div className="flex items-center">
              <input
                type="checkbox"
                id="is_admin"
                checked={isAdmin}
                onChange={(e) => setIsAdmin(e.target.checked)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <label htmlFor="is_admin" className="ml-2 block text-sm text-gray-700">
                设为管理员
              </label>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                可访问文档
              </label>
              <DocumentSelector
                selectedDocs={selectedDocs}
                onChange={setSelectedDocs}
                availableDocs={availableDocs}
              />
            </div>
          </div>
          <div className="flex justify-end space-x-3 mt-6">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg"
            >
              取消
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              创建
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// 编辑用户弹窗组件
function EditUserModal({ user, onClose, onSubmit, availableDocs }: {
  user: User;
  onClose: () => void;
  onSubmit: (data: { display_name: string; is_admin: boolean; allowed_dirs: string; is_active: boolean }) => void;
  availableDocs: DocumentEntry[];
}) {
  const [displayName, setDisplayName] = useState(user.display_name || '');
  const [isAdmin, setIsAdmin] = useState(user.is_admin);
  const [isActive, setIsActive] = useState(user.is_active);
  const [selectedDocs, setSelectedDocs] = useState<string[]>(user.allowed_dirs || []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      display_name: displayName,
      is_admin: isAdmin,
      is_active: isActive,
      allowed_dirs: selectedDocs.join(',') || null as unknown as string
    });
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 w-full max-w-lg">
        <h3 className="text-lg font-semibold mb-4">编辑用户权限 - {user.username}</h3>
        <form onSubmit={handleSubmit}>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">中文名</label>
              <input
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                placeholder="例如：郑栋峰"
              />
            </div>
            <div className="flex items-center">
              <input
                type="checkbox"
                id="edit_is_admin"
                checked={isAdmin}
                onChange={(e) => setIsAdmin(e.target.checked)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <label htmlFor="edit_is_admin" className="ml-2 block text-sm text-gray-700">
                管理员权限
              </label>
            </div>
            <div className="flex items-center">
              <input
                type="checkbox"
                id="edit_is_active"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              />
              <label htmlFor="edit_is_active" className="ml-2 block text-sm text-gray-700">
                账号启用
              </label>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                可访问文档
              </label>
              <DocumentSelector
                selectedDocs={selectedDocs}
                onChange={setSelectedDocs}
                availableDocs={availableDocs}
              />
            </div>
          </div>
          <div className="flex justify-end space-x-3 mt-6">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-gray-700 hover:bg-gray-100 rounded-lg"
            >
              取消
            </button>
            <button
              type="submit"
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              保存
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
