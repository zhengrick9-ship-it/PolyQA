"""
本地 Agent 调用服务

支持多种 Agent Provider:
- MiniMax Anthropic 兼容接口 (主)
- Codex (备选)
"""
import subprocess
import json
import re
import httpx
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod
from enum import Enum


USERNAME_IDENTITY_MAP: Dict[str, Dict[str, Any]] = {
    "zhengdongfeng": {"display_name": "郑栋峰", "aliases": ["郑栋峰"]},
    "zhengsiqi": {"display_name": "郑思绮", "aliases": ["郑思绮"]},
    "linxiaochuan": {"display_name": "林小川", "aliases": ["林小川"]},
    "jianghao": {"display_name": "蒋浩", "aliases": ["蒋浩"]},
    "hufangqin": {"display_name": "胡芳琴", "aliases": ["胡芳琴"]},
    "luoxing": {"display_name": "罗星", "aliases": ["罗星"]},
    "pengyang": {"display_name": "彭洋", "aliases": ["彭洋"]},
    "xiujingjing": {"display_name": "修晶晶", "aliases": ["修晶晶"]},
}


class AgentProvider(str, Enum):
    KIMI = "kimi"
    CODEX = "codex"


class AgentAdapter(ABC):
    """Agent 适配器基类"""

    @abstractmethod
    def query(self,
              question: str,
              user_info: Dict[str, Any],
              session_context: List[Dict[str, str]],
              knowledge_dir: str) -> Dict[str, Any]:
        """调用 Agent 获取回答"""
        pass


class KimiAdapter(AgentAdapter):
    """MiniMax Anthropic 兼容接口适配器"""

    def __init__(
        self,
        knowledge_dir: str,
        model: Optional[str] = None,
        base_url: str = "",
        auth_token: str = "",
        timeout_ms: int = 3000000,
    ):
        self.knowledge_dir = knowledge_dir
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.auth_token = auth_token
        self.timeout_ms = timeout_ms
        self.system_prompt = self._build_system_prompt()

    def _build_system_prompt(self) -> str:
        return """你是一个本地 AI Agent 助手，只能根据提供的内部文档回答问题。

## 工作方式

1. 先阅读提供的完整文档内容，再回答用户问题。
2. 不要自己做额外检索逻辑，不要假设文档外的信息。
3. 如果问题涉及分工、项目负责人、条线分工、任务进度、截止时间，都从文档原文中直接提取。
4. 如果问题使用“我”“我的”“本人”等第一人称，要优先结合当前登录用户信息，将问题理解为该用户对应姓名后再匹配文档。
5. 找不到明确答案时，直接说“未在当前文档中找到明确信息”。

## 回答要求

1. 结论优先，简洁直接。
2. 适合表格的内容就用标准 Markdown 表格。
3. 分工/条线类问题不要遗漏任何文档中已有条目。
4. 如果已经给出当前登录用户对应姓名，就直接按该姓名筛选结果，禁止再追问“请告知姓名/岗位”。
5. 如果问题是个人待办、我的项目、我负责的内容，只返回该用户本人相关条目，不要返回全量清单。
6. 不要说“根据文档”“我读取到”等套话。
7. 如果当前账号没有可用的姓名映射，且用户又在问“我/我的”，要明确说明无法识别当前账号对应姓名。
8. 不要编造、补全或猜测未写明的信息。
"""

    @staticmethod
    def _resolve_user_identity(user_info: Dict[str, Any]) -> Dict[str, Any]:
        username = str((user_info or {}).get("username", "")).strip()
        explicit_display_name = str((user_info or {}).get("display_name", "")).strip()
        mapped = USERNAME_IDENTITY_MAP.get(username.lower(), {})
        display_name = explicit_display_name or str(mapped.get("display_name", "")).strip()
        aliases = [str(alias).strip() for alias in mapped.get("aliases", []) if str(alias).strip()]

        if display_name and display_name not in aliases:
            aliases.insert(0, display_name)

        return {
            "username": username,
            "display_name": display_name,
            "aliases": aliases,
        }

    @staticmethod
    def _contains_first_person_reference(question: str) -> bool:
        if not question:
            return False

        explicit_markers = [
            "我的",
            "我本人",
            "本人",
            "我负责",
            "我名下",
            "我手上",
            "我的待办",
            "我的任务",
            "我的项目",
            "帮我查",
            "帮我看",
            "给我看",
            "给我查",
        ]
        if any(marker in question for marker in explicit_markers):
            return True

        return bool(re.search(r"我(?!们)", question))

    @staticmethod
    def _rewrite_question_for_identity(question: str, display_name: str) -> str:
        if not question or not display_name:
            return question

        rewritten = question
        rewritten = rewritten.replace("我本人", display_name)
        rewritten = rewritten.replace("本人", display_name)
        rewritten = rewritten.replace("我的", f"{display_name}的")
        rewritten = rewritten.replace("自己", display_name)
        rewritten = re.sub(r"我(?!们)", display_name, rewritten)
        return rewritten

    @staticmethod
    def _resolve_data_dir(knowledge_dir: str) -> Path:
        candidate = Path(knowledge_dir)
        if candidate.name.lower() == "data":
            return candidate

        nested = candidate / "data"
        if nested.exists():
            return nested

        return candidate

    @staticmethod
    def _collect_quick_docs(data_dir: Path) -> List[Path]:
        quick_dir = data_dir / "quick"
        preferred = [
            "项目分工表20260421.md",
            "财务部2026年工作目标.md",
            "财务部2026年重点工作_完整版.md",
        ]
        docs: List[Path] = []
        for name in preferred:
            path = quick_dir / name
            if path.exists():
                docs.append(path)
        return docs

    @staticmethod
    def _read_doc(path: Path) -> str:
        return path.read_text(encoding="utf-8").strip()

    def _call_anthropic_messages(self, prompt: str) -> Dict[str, Any]:
        if not self.base_url or not self.auth_token:
            raise RuntimeError("MiniMax API 配置不完整")

        url = f"{self.base_url}/v1/messages"
        headers = {
            "x-api-key": self.auth_token,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "system": self.system_prompt,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt,
                        }
                    ],
                }
            ],
        }

        with httpx.Client(timeout=self.timeout_ms / 1000.0) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _extract_text_from_response(data: Dict[str, Any]) -> str:
        blocks = data.get("content", [])
        texts: List[str] = []
        for block in blocks:
            if isinstance(block, dict) and block.get("type") == "text":
                text = block.get("text", "").strip()
                if text:
                    texts.append(text)
        return "\n".join(texts).strip()

    def query(self,
              question: str,
              user_info: Dict[str, Any],
              session_context: List[Dict[str, str]],
              knowledge_dir: str) -> Dict[str, Any]:
        """调用 MiniMax Anthropic 兼容接口获取回答"""
        data_dir = self._resolve_data_dir(knowledge_dir)
        quick_docs = self._collect_quick_docs(data_dir)
        identity = self._resolve_user_identity(user_info)

        if self._contains_first_person_reference(question) and not identity["display_name"]:
            return {
                "answer": "当前账号暂未配置对应中文姓名，无法准确识别“我/我的”指向。请直接使用姓名提问，或联系管理员补充账号映射。",
                "source_files": [],
                "confidence": "low"
            }

        prompt = self._build_prompt(question, user_info, session_context, str(data_dir))
        default_source_files = [f"quick/{doc.name}" for doc in quick_docs]

        try:
            start_time = datetime.now()
            print(f"[MiniMax 调用开始] {start_time.strftime('%H:%M:%S')} - 模型：{self.model}")
            print(f"[MiniMax 调用开始] 问题：{question[:50]}...")
            response_data = self._call_anthropic_messages(prompt)
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"[MiniMax 调用完成] 耗时 {elapsed:.1f}秒")

            answer = self._extract_text_from_response(response_data)
            if not answer:
                raise RuntimeError("MiniMax 返回内容为空")

            source_files, confidence, cleaned_answer = self._parse_structured_response(answer)
            normalized_answer = cleaned_answer.replace('"', '').replace("'", '')

            fallback_patterns = [
                r"暂无",
                r"未找到",
                r"没有找到",
                r"没有直接",
                r"没有相关",
                r"没有提及",
                r"没有说明",
                r"没有记录",
                r"无法从文档",
                r"文档中没有",
                r"^没有",
                r"查不到",
                r"不了解",
                r"不清楚",
                r"不存在",
                r"抱歉.*没有",
            ]
            has_fallback = any(re.search(pattern, normalized_answer, re.IGNORECASE) for pattern in fallback_patterns)
            if has_fallback:
                cleaned_answer += "\n\n【注意】以上信息为相似内容匹配，请注意核实。"

            return {
                "answer": cleaned_answer,
                "source_files": source_files or default_source_files,
                "confidence": "low" if has_fallback else confidence
            }

        except httpx.TimeoutException:
            print("[MiniMax 执行错误] 响应超时")
            return {
                "answer": "抱歉，问题处理超时（超过 10 分钟），请稍后重试。如问题复杂，建议拆分成多个小问题。",
                "source_files": [],
                "confidence": "low"
            }
        except httpx.HTTPStatusError as e:
            detail = e.response.text[:500] if e.response is not None else str(e)
            print(f"[MiniMax 执行错误] HTTP {e.response.status_code if e.response else 'unknown'}: {detail}")
            return {
                "answer": "抱歉，模型服务调用失败，请稍后重试。",
                "source_files": [],
                "confidence": "low"
            }
        except Exception as e:
            print(f"[MiniMax 执行错误] {type(e).__name__}: {str(e)}")
            return {
                "answer": "抱歉，处理过程中出现异常，请稍后重试。",
                "source_files": [],
                "confidence": "low"
            }

    def _build_prompt(self,
                      question: str,
                      user_info: Dict[str, Any],
                      session_context: List[Dict[str, str]],
                      knowledge_dir: str) -> str:
        """构建传递给 Kimi 的完整 prompt"""
        data_dir = self._resolve_data_dir(knowledge_dir)
        quick_docs = self._collect_quick_docs(data_dir)
        identity = self._resolve_user_identity(user_info)
        has_first_person = self._contains_first_person_reference(question)
        resolved_question = question

        if has_first_person and identity["display_name"]:
            resolved_question = self._rewrite_question_for_identity(question, identity["display_name"])

        doc_sections: List[str] = []
        for doc in quick_docs:
            try:
                doc_sections.append(f"## 文档：{doc.name}\n{self._read_doc(doc)}")
            except Exception as e:
                print(f"[Warning] 无法读取 {doc}: {e}")

        parts = [
            self.system_prompt,
            f"## 知识目录\n{data_dir}",
            "",
            "## 当前可读文档",
            "\n".join(f"- quick/{doc.name}" for doc in quick_docs),
            "",
            "---",
        ]

        if identity["username"]:
            parts.extend([
                "",
                "## 当前登录用户",
                f"- 账号：{identity['username']}",
                f"- 文档姓名：{identity['display_name'] or '未配置'}",
            ])

            if identity["aliases"]:
                parts.append(f"- 匹配别名：{'、'.join(identity['aliases'])}")

            if has_first_person:
                if identity["display_name"]:
                    parts.append(f"- 第一人称解释：本题中的“我/我的/本人”均指 {identity['display_name']}")
                    if resolved_question != question:
                        parts.append(f"- 身份解析后的问题：{resolved_question}")
                else:
                    parts.append("- 第一人称解释：当前账号没有可用的中文姓名映射，无法精确匹配。")

            parts.extend([
                "",
                "---",
            ])

        if has_first_person and identity["display_name"]:
            parts.extend([
                "",
                "## 本题硬性指令",
                f"1. 当前用户已确定为：{identity['display_name']}。",
                f"2. 用户问题中的“我/我的/本人”一律解释为：{identity['display_name']}。",
                f"3. 你只允许返回与 {identity['display_name']} 直接相关的结果。",
                "4. 禁止要求用户再次提供姓名、岗位或条线。",
                "5. 如果问题是待办/任务，优先从任务文档中筛选牵头人包含该姓名的记录。",
                "6. 如果问题是项目/分工，优先从项目分工表中筛选负责人字段包含该姓名的记录。",
                "",
                "---",
            ])

        if session_context:
            parts.extend([
                "",
                "## 最近会话上下文",
                "\n".join(
                    f"{'用户' if msg['role'] == 'user' else '助手'}: {msg['content']}"
                    for msg in session_context[-4:]
                ),
                "",
                "---",
            ])

        if doc_sections:
            parts.extend([
                "",
                "## 文档全文",
                "\n\n".join(doc_sections),
                "",
                "---",
            ])

        parts.append(f"## 当前问题\n{resolved_question}")
        return "\n".join(parts)

    def _parse_structured_response(self, response: str) -> tuple:
        """
        从响应中提取结构化的来源文件和置信度，同时清理 Markdown 格式

        解析格式：【来源：文件 1; 文件 2】
        """
        try:
            source_files = []
            confidence = "medium"
            cleaned_response = response

            # 匹配【来源：文件 1; 文件 2】格式
            source_pattern = r'【来源：([^】]+)】'
            match = re.search(source_pattern, response)

            if match:
                source_text = match.group(1)
                # 用分号或顿号分隔
                files = re.split(r'[;,]', source_text)
                source_files = [f.strip() for f in files if f.strip()]
                # 移除来源标注行，保留其余回答
                cleaned_response = re.sub(r'\n?\s*【来源：[^】]+】\s*$', '', response).strip()
            else:
                # 降级：尝试从文本中提取文件路径
                pattern = r'[\(\[]([^)]+\.(md|txt|pdf|xlsx|xls|csv))[\)\]]'
                matches = re.findall(pattern, response, re.IGNORECASE)
                source_files = list(set([m[0] for m in matches]))[:10]

            # 清理 Markdown 格式标记
            cleaned_response = self._clean_markdown(cleaned_response)

            return source_files, confidence, cleaned_response
        except Exception as e:
            print(f"[_parse_structured_response 错误] {type(e).__name__}: {str(e)}")
            # 解析失败，返回原始响应
            return [], "low", response[:5000]  # 限制长度

    def _clean_markdown(self, text: str) -> str:
        """
        清理 Markdown 格式标记，使其更适合纯文本显示

        - 移除 ** 加粗标记
        - 移除 * 斜体标记
        - 移除 # 标题标记
        - 移除 > 引用标记
        - 移除行内代码标记
        - 清理数字后的多余空格
        """
        import re

        # 移除 ** 加粗标记 (**text** -> text)
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)

        # 移除 * 斜体标记 (*text* -> text)
        text = re.sub(r'\*([^*]+)\*', r'\1', text)

        # 移除 # 标题标记 (### text -> text)
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)

        # 移除 > 引用标记 (> text -> text)
        text = re.sub(r'^>\s*', '', text, flags=re.MULTILINE)

        # 移除行内代码标记 (`code` -> code)
        text = re.sub(r'`([^`]+)`', r'\1', text)

        # 清理项目符号 (- text -> text)
        text = re.sub(r'^\s*[-•]\s+', '', text, flags=re.MULTILINE)

        # 清理数字列表后的多余空格 (1. text -> 1. text)
        text = re.sub(r'^(\d+)\.\s+', r'\1. ', text, flags=re.MULTILINE)

        return text


class CodexAdapter(AgentAdapter):
    """Codex Agent 适配器（备选）"""

    def query(self,
              question: str,
              user_info: Dict[str, Any],
              session_context: List[Dict[str, str]],
              knowledge_dir: str) -> Dict[str, Any]:
        """调用 Codex Agent"""
        prompt = self._build_prompt(question, session_context, knowledge_dir)

        try:
            start_time = datetime.now()
            print(f"[Codex 调用开始] {start_time.strftime('%H:%M:%S')}")
            result = subprocess.run(
                ["codex", "task", "--fresh", "--effort", "high", prompt],
                capture_output=True,
                text=True,
                timeout=600,  # 10 分钟
                shell=False
            )
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"[Codex 调用完成] 耗时 {elapsed:.1f}秒")

            if result.returncode == 0:
                answer = result.stdout.strip()
                # 复用来源文件解析逻辑
                source_files, confidence, cleaned_answer = self._parse_structured_response(answer)

                # 检查 Codex 是否表示没有找到答案
                # 使用与 KimiAdapter 相同的规范化处理和正则模式
                normalized_answer = cleaned_answer.replace('"', '').replace("'", '').replace('"', '').replace('"', '').replace('(', '(').replace(')', ')').replace('(', '(').replace(')', ')')

                fallback_patterns = [
                    r"暂无", r"未找到", r"没有找到", r"没有直接",
                    r"没有相关", r"没有提及", r"没有说明", r"没有记录",
                    r"无法从文档", r"文档中没有", r"查不到", r"不了解",
                    r"不清楚", r"不存在", r"抱歉.*没有",
                ]

                has_fallback = any(re.search(pattern, normalized_answer, re.IGNORECASE) for pattern in fallback_patterns)

                # 如果 Codex 表示没有找到答案，追加兜底提示
                if has_fallback:
                    cleaned_answer += "\n\n【注意】以上信息为相似内容匹配，请注意核实。"

                return {
                    "answer": cleaned_answer,
                    "source_files": source_files,
                    "confidence": "low" if has_fallback else confidence
                }
            else:
                print(f"[Codex 执行错误] returncode={result.returncode}, stderr={result.stderr}")
                return {
                    "answer": "抱歉，当前处理失败，请稍后重试。",
                    "source_files": [],
                    "confidence": "low"
                }

        except subprocess.TimeoutExpired:
            elapsed = (datetime.now() - start_time).total_seconds()
            print(f"[Codex 执行错误] 响应超时 (耗时 {elapsed:.1f}秒，上限 600 秒)")
            return {
                "answer": "抱歉，问题处理超时（超过 10 分钟），请稍后重试。如问题复杂，建议拆分成多个小问题。",
                "source_files": [],
                "confidence": "low"
            }
        except FileNotFoundError:
            print("[Codex 执行错误] CLI 未找到")
            return {
                "answer": "抱歉，Codex 服务未启动，请联系管理员。",
                "source_files": [],
                "confidence": "low"
            }
        except Exception as e:
            print(f"[Codex 执行错误] {type(e).__name__}: {str(e)}")
            return {
                "answer": "抱歉，处理过程中出现异常，请稍后重试。",
                "source_files": [],
                "confidence": "low"
            }

    def _build_prompt(self, question: str, session_context: List[Dict[str, str]], knowledge_dir: str) -> str:
        parts = [f"知识目录：{knowledge_dir}", ""]
        if session_context:
            parts.append("会话历史:")
            for msg in session_context[-5:]:
                parts.append(f"{msg['role']}: {msg['content']}")
            parts.append("")
        parts.append(f"问题：{question}")
        return "\n".join(parts)

    def _parse_structured_response(self, response: str) -> tuple:
        """
        从响应中提取结构化的来源文件和置信度
        复用与 KimiAdapter 相同的解析逻辑
        """
        source_files = []
        confidence = "medium"
        cleaned_response = response

        # 匹配【来源：文件 1; 文件 2】格式
        source_pattern = r'【来源：([^】]+)】'
        match = re.search(source_pattern, response)

        if match:
            source_text = match.group(1)
            files = re.split(r'[;,]', source_text)
            source_files = [f.strip() for f in files if f.strip()]
            cleaned_response = re.sub(r'\n?\s*【来源：[^】]+】\s*$', '', response).strip()
        else:
            # 降级：尝试从文本中提取文件路径
            pattern = r'[\(\[]([^)]+\.(md|txt|pdf|xlsx|xls|csv))[\)\]]'
            matches = re.findall(pattern, response, re.IGNORECASE)
            source_files = list(set([m[0] for m in matches]))[:10]

        return source_files, confidence, cleaned_response


class AgentService:
    """Agent 服务 - 统一管理多个 Agent Provider"""

    def __init__(self, default_provider: AgentProvider = AgentProvider.KIMI,
                 knowledge_dir: str = None, model: Optional[str] = None):
        from app.core.config import settings
        self.default_provider = default_provider
        self.adapters: Dict[AgentProvider, AgentAdapter] = {}
        self.knowledge_dir = knowledge_dir or settings.KNOWLEDGE_BASE_DIR
        self.model = model or settings.ANTHROPIC_MODEL
        auth_token = settings.ANTHROPIC_AUTH_TOKEN or settings.ANTHROPIC_API_KEY

        self.adapters[AgentProvider.KIMI] = KimiAdapter(
            self.knowledge_dir,
            self.model,
            settings.ANTHROPIC_BASE_URL,
            auth_token,
            settings.API_TIMEOUT_MS,
        )
        self.adapters[AgentProvider.CODEX] = CodexAdapter()

    def query(self,
              question: str,
              user_info: Dict[str, Any],
              session_context: List[Dict[str, str]],
              provider: Optional[AgentProvider] = None,
              knowledge_dir: Optional[str] = None) -> Dict[str, Any]:
        provider = provider or self.default_provider
        adapter = self.adapters.get(provider)

        if not adapter:
            return {"answer": f"未知的 Agent Provider: {provider}", "source_files": [], "confidence": "low"}

        return adapter.query(
            question=question,
            user_info=user_info,
            session_context=session_context,
            knowledge_dir=knowledge_dir or self.knowledge_dir
        )

    def switch_provider(self, provider: AgentProvider):
        self.default_provider = provider

    def get_available_providers(self) -> List[str]:
        return [p.value for p in self.adapters.keys()]


# 全局实例
agent_service = AgentService()
