"""Integrated local services for LOKY's formerly-partial capabilities.

Safe-by-default: no arbitrary shell execution, no silent file overwrite, no
background screen capture, and no automatic process termination.
"""
from __future__ import annotations
import ast, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile, threading, uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import luna_gate  # البوابة المركزية — توصيل fs_write عند نقطة التنفيذ (D-03)
from modules.foundation.permissions import PermissionDenied

IMAGE_ANALYSIS_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff'}

DEFAULT_STATE = {'wake_word_enabled': True}


def is_image_attachment(path: str | Path) -> bool:
    """Return whether an attachment is a supported image for visual analysis."""
    try:
        candidate = Path(path)
        return candidate.suffix.lower() in IMAGE_ANALYSIS_EXTENSIONS and candidate.is_file()
    except (TypeError, OSError, ValueError):
        return False


class PartialFeatureSuite:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.data_dir = self.root / 'lok_data'
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.data_dir / 'partial_features.json'
        self._lock = threading.RLock()
        self._jobs_lock = threading.RLock()
        self._job_threads: dict[str, threading.Thread] = {}
        self._closed = False
        self._closing = False
        self.state = self._load()

    def _load(self):
        try:
            value = json.loads(self.state_path.read_text(encoding='utf-8'))
            state = value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            state = {}
        for key, default in DEFAULT_STATE.items():
            state.setdefault(key, default)
        return state

    def _save(self):
        with self._lock:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix='partial_', suffix='.tmp', dir=self.data_dir)
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as f:
                    json.dump(self.state, f, ensure_ascii=False, indent=2)
                    f.flush(); os.fsync(f.fileno())
                os.replace(tmp, self.state_path)
            finally:
                try: os.unlink(tmp)
                except OSError: pass

    @staticmethod
    def _now(): return datetime.now().astimezone().isoformat(timespec='seconds')

    def privacy(self, mode: str | None = None) -> str:
        modes = {'عادي':'normal', 'متوازن':'balanced', 'خاص':'private', 'خصوصية':'private'}
        current = self.state.get('privacy_mode', 'normal')
        if mode:
            chosen = modes.get(mode.strip().lower())
            if not chosen: return 'الأوضاع المتاحة: عادي، متوازن، خاص.'
            self.state['privacy_mode'] = chosen; self._save(); current = chosen
        labels = {'normal':'عادي: الوظائف المحلية المعتادة، مع الالتزام بمفاتيح التفعيل.',
                  'balanced':'متوازن: لا تُسجل تفاصيل محتوى الملفات في سجل التدقيق؛ وتظل الأوامر المحلية عند الطلب.',
                  'private':'خاص: يمنع إرسال المحادثة والمرفقات إلى الخدمات السحابية، ويوقف الرد الصوتي والتعلم المستقل.'}
        return 'وضع الخصوصية الحالي: ' + labels.get(current, labels['normal'])

    def explain(self, action: str) -> str:
        descriptions = {
            'افتح برنامج':'سيفتح البرنامج الذي حددته. لن يتم تثبيت برامج أو تشغيل ملفات مجهولة.',
            'افتح ملف':'سيفتح الملف المحدد فقط؛ لن يتم تعديل محتواه.',
            'أنشئ ملف':'سيُنشأ ملف جديد داخل مجلد LOKY/generated دون استبدال ملف موجود.',
            'افحص ملف':'سيُقرأ الملف ويُحسب SHA-256 وتُفحص مؤشرات بنيوية؛ هذا ليس مضاد فيروسات.',
            'اقرأ الشاشة':'ستُلتقط صورة واحدة للشاشة عند الطلب وتُمرر لمحرك OCR المحلي إذا كان مثبتًا.',
            'فهرس مجلد':'ستُقرأ أنواع ملفات نصية محددة من المجلد الذي تختاره لبناء فهرس محلي.'}
        for key, value in descriptions.items():
            if action.strip().startswith(key): return 'قبل التنفيذ: ' + value
        return 'قبل التنفيذ: سأتعامل مع الأمر المحدد فقط، وأطلب تأكيدًا لأي إجراء قد يغيّر ملفات أو إعدادات.'

    def log_source(self, url: str, note: str = '') -> str:
        if not re.match(r'^https?://', url.strip(), re.I): return 'أدخل رابطًا يبدأ بـ http:// أو https://.'
        rows = self.state.setdefault('sources', [])
        rows.append({'url':url.strip(), 'note':note[:500], 'saved_at':self._now(), 'verified':False})
        self.state['sources'] = rows[-500:]; self._save()
        return 'تم حفظ الرابط في سجل المصادر. الحفظ لا يعني التحقق من صحة المصدر.'


    def verify_claim(self, claim: str, api_key: str | None = None) -> str:
        if not api_key:
            return 'التحقق من الادعاءات يحتاج اتصال Groq ومفتاح API. يمكنك استخدام سجل المصادر محليًا دون اتصال.'
        try:
            from groq import Groq
            client = Groq(api_key=api_key, timeout=90, max_retries=1)
            response = client.chat.completions.create(
                model='openai/gpt-oss-20b',
                messages=[
                    {'role': 'system', 'content': ('تحقق من الادعاء باستخدام البحث على الويب. لا تعتبر نتيجة بحث واحدة كافية. '
                     'ابحث عن مصادر أولية أو موثوقة مستقلة، وميّز بين مؤكد ومتنازع عليه وغير مثبت. '
                     'أدرج روابط المصادر وتاريخها إن توفر، ولا تخترع أي مرجع.')},
                    {'role': 'user', 'content': 'تحقق من هذا الادعاء: ' + claim[:3000]}
                ],
                tools=[{'type': 'browser_search'}],
                max_completion_tokens=1600,
                temperature=0.1,
            )
            answer = response.choices[0].message.content or 'لم يرجع البحث نتيجة واضحة.'
            return 'نتيجة التحقق المدعوم بالبحث:\n' + answer.strip() + '\n\nراجع الروابط الأصلية قبل الاعتماد على النتيجة.'
        except Exception as exc:
            return f'تعذر التحقق المدعوم بالبحث: {type(exc).__name__}: {exc}'

    def sources_report(self) -> str:
        rows = self.state.get('sources', [])
        if not rows: return 'سجل المصادر فارغ. استخدم: سجل مصدر https://example.com | ملاحظة'
        return '\n'.join(f"{i}. {x['url']} — {x.get('note') or 'بدون ملاحظة'} — غير متحقق آليًا" for i,x in enumerate(rows[-20:],1))

    def monitor_downloads(self, folder: str | Path | None = None) -> str:
        """Monitor Downloads metadata and statically inspect completed new/changed files.

        Partial-download suffixes are reported as in-progress. No file is opened,
        executed, installed, deleted, or uploaded by this feature.
        """
        target = Path(folder).expanduser().resolve() if folder else (Path.home() / "Downloads").resolve()
        if not target.is_dir():
            return f"مجلد التنزيلات غير موجود: {target}"
        previous = self.state.setdefault("download_monitor_seen", {})
        initialized = bool(self.state.get("download_monitor_initialized", False))
        current: dict[str, dict[str, Any]] = {}
        changed: list[Path] = []
        in_progress: list[str] = []
        partial_suffixes = (".crdownload", ".part", ".partial", ".download", ".tmp")
        try:
            for item in target.iterdir():
                try:
                    if not item.is_file():
                        continue
                    stat = item.stat()
                    signature = {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns}
                    key = str(item.resolve())
                    current[key] = signature
                    if item.name.lower().endswith(partial_suffixes):
                        in_progress.append(item.name)
                    elif previous.get(key) != signature:
                        changed.append(item)
                except OSError:
                    continue
        except OSError as exc:
            return f"تعذر فحص مجلد التنزيلات: {exc}"
        self.state["download_monitor_seen"] = current
        self.state["download_monitor_initialized"] = True
        self._save()
        if not initialized:
            lines = [f"تم إنشاء خط أساس لمراقبة {target}. عدد الملفات الحالية: {len(current)}."]
            if in_progress:
                lines.append("تنزيلات ما زالت غير مكتملة: " + "، ".join(sorted(in_progress)[:20]))
            lines.append("ستظهر الملفات الجديدة بعد رصدها. لا يتم فتح الملفات أو تشغيلها أو تثبيتها تلقائيًا.")
            return "\n".join(lines)
        if not changed and not in_progress:
            return f"لا توجد ملفات جديدة أو متغيرة أو تنزيلات غير مكتملة في: {target}."
        lines = []
        if changed:
            lines.append(f"رصدت {len(changed)} ملفًا جديدًا أو متغيرًا في {target}:")
            try:
                from lok_capabilities import FileSafetyInspector
            except Exception as exc:
                lines.append(f"تعذر تحميل الفاحص الثابت: {exc}")
                FileSafetyInspector = None
            if FileSafetyInspector is not None:
                for item in sorted(changed, key=lambda x: x.name.casefold())[:40]:
                    try:
                        result = FileSafetyInspector.inspect(item)
                        flags = "؛ ".join(result["flags"]) if result["flags"] else "لا توجد مؤشرات بنيوية واضحة"
                        lines.append(f"• {item.name} — {result['size']:,} بايت — {result['verdict']} — {flags}")
                        if item.suffix.lower() in {".exe", ".msi", ".msix", ".appx", ".bat", ".cmd", ".ps1"}:
                            lines.append(f"  ملف قابل للتثبيت أو التنفيذ؛ راجعه يدويًا قبل تشغيله: {item.name}")
                    except Exception as exc:
                        lines.append(f"• {item.name} — تعذر فحصه: {exc}")
            if len(changed) > 40:
                lines.append(f"... و{len(changed)-40} ملفًا إضافيًا لم تُعرض تفاصيلها.")
        if in_progress:
            lines.append("تنزيلات لم يكتمل نقلها بعد: " + "، ".join(sorted(in_progress)[:20]))
        lines.append("الفحص محلي وأولي وليس مضاد فيروسات. لا يتم فتح الملفات أو تشغيلها أو تثبيتها أو حذفها تلقائيًا.")
        return "\n".join(lines)

    def health(self) -> str:
        """Read-only local device report; never scans personal files or changes settings."""
        import platform
        lines = ['تقرير حالة الجهاز (قراءة فقط):']
        try:
            import psutil
        except Exception:
            psutil = None
        try:
            lines.append(f'اسم الجهاز: {platform.node() or "غير متاح"}')
            lines.append(f'النظام: {platform.system()} {platform.release()} ({platform.machine()})')
            processor = platform.processor().strip()
            if processor:
                lines.append(f'المعالج: {processor}')
            if psutil is not None:
                try:
                    cpu_count = psutil.cpu_count(logical=True)
                    if cpu_count:
                        lines.append(f'عدد أنوية المعالجة المنطقية: {cpu_count}')
                    cpu = psutil.cpu_percent(interval=0.25)
                    lines.append(f'استخدام المعالج حاليًا: {cpu:.0f}%')
                except Exception:
                    lines.append('استخدام المعالج: غير متاح')
                try:
                    vm = psutil.virtual_memory()
                    lines.append(f'الذاكرة RAM: {vm.total/1024**3:.1f} GB إجمالي، {vm.percent:.0f}% مستخدم، {vm.available/1024**3:.1f} GB متاح')
                except Exception:
                    lines.append('الذاكرة RAM: تعذر قراءتها')
                try:
                    root_path = self.root.anchor or str(self.root)
                    disk = psutil.disk_usage(root_path)
                    lines.append(f'قرص النظام: {disk.total/1024**3:.1f} GB إجمالي، {disk.percent:.0f}% مستخدم، {disk.free/1024**3:.1f} GB متاح')
                except Exception:
                    lines.append('القرص: تعذر قراءة المساحة')
                try:
                    battery = psutil.sensors_battery()
                    if battery:
                        state = 'متصل بالشاحن' if battery.power_plugged else 'يعمل على البطارية'
                        lines.append(f'البطارية: {battery.percent:.0f}% — {state}')
                except Exception:
                    pass
                try:
                    boot = datetime.fromtimestamp(psutil.boot_time()).astimezone()
                    lines.append(f'آخر تشغيل للنظام: {boot.strftime("%Y-%m-%d %H:%M")}')
                except Exception:
                    pass
            else:
                lines.append('مؤشرات CPU/RAM/القرص غير متاحة: مكتبة psutil غير مثبتة.')
            lines.append('لم أفتح ملفاتك أو أغيّر أي إعداد؛ هذه قراءة لمؤشرات النظام فقط.')
            return '\n'.join(lines)
        except Exception as exc:
            return f'تعذر قراءة بعض معلومات الجهاز: {exc}\nلم يتم إجراء أي تغيير على الجهاز.'

    def windows(self) -> str:
        if os.name != 'nt': return 'إدارة النوافذ المتقدمة متاحة على Windows فقط.'
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32; rows=[]
            callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            EnumWindows = user32.EnumWindows; EnumWindows.argtypes=[callback_type,wintypes.LPARAM]; EnumWindows.restype=wintypes.BOOL
            def callback(hwnd, _):
                if user32.IsWindowVisible(hwnd):
                    n=user32.GetWindowTextLengthW(hwnd)
                    if n:
                        buf=ctypes.create_unicode_buffer(n+1); user32.GetWindowTextW(hwnd,buf,n+1)
                        if buf.value.strip(): rows.append(buf.value.strip())
                return True
            EnumWindows(callback_type(callback),0)
            return 'النوافذ المفتوحة:\n'+'\n'.join(f'• {x}' for x in rows[:40]) if rows else 'لم أجد نوافذ ظاهرة.'
        except Exception as exc: return f'تعذر تعداد النوافذ: {exc}'

    def create_file(self, filename: str, content: str) -> str:
        if not self.state.setdefault('permission_gates', {}).get('file_create', False):
            return 'إنشاء الملفات ممنوع افتراضيًا. اسمح به أولًا باستخدام: الصلاحية إنشاء ملفات سماح.'
        name=Path(filename.strip()).name
        if not name or name in {'.','..'}: return 'اسم الملف غير صالح.'
        if Path(name).suffix.lower() not in {'.txt','.md','.py','.json','.csv','.html','.css'}:
            return 'الصيغ المسموحة: TXT, MD, PY, JSON, CSV, HTML, CSS.'
        folder=self.root/'generated'; folder.mkdir(exist_ok=True)
        target=(folder/name).resolve()
        if target.parent != folder.resolve(): return 'المسار غير مسموح.'
        if target.exists(): return f'الملف موجود بالفعل ولن أستبدله: {target}'
        if len(content)>100000: return 'المحتوى أطول من الحد المسموح (100 ألف حرف).'
        try:
            luna_gate.require('fs_write', f'create file: {target}', origin='user')
        except PermissionDenied as gate_error:
            return f'رُفض بواسطة نظام الصلاحيات المركزية: {gate_error}'
        target.write_text(content,encoding='utf-8')
        return f'تم إنشاء الملف: {target}'


    def prepare_file_edit(self, path: str, old_text: str, new_text: str) -> str:
        target = Path(path.strip().strip('"')).expanduser().resolve()
        if not target.is_file(): return 'الملف المطلوب تعديله غير موجود.'
        if target.stat().st_size > 2 * 1024 * 1024: return 'الملف أكبر من الحد الآمن للتعديل (2 ميجابايت).'
        if len(old_text) > 20000 or len(new_text) > 20000: return 'مقطع التعديل يتجاوز 20 ألف حرف.'
        try: content = target.read_text(encoding='utf-8')
        except Exception as exc: return f'التعديل متاح للملفات النصية UTF-8 فقط: {exc}'
        occurrences = content.count(old_text)
        if occurrences != 1: return f'لم أجهز التعديل: المقطع القديم ظهر {occurrences} مرة؛ يجب أن يظهر مرة واحدة بالضبط.'
        pending_id = uuid.uuid4().hex[:8]
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        pending = self.state.setdefault('pending_edits', {})
        pending[pending_id] = {'path': str(target), 'old_text': old_text, 'new_text': new_text,
                               'sha256': digest, 'created_at': self._now()}
        self._save()
        return (f'معاينة تعديل جاهزة بالمعرّف {pending_id}.\nالملف: {target}\n'
                f'قبل: {old_text[:400]}\nبعد: {new_text[:400]}\n'
                f'لم يتم تغيير الملف بعد. للموافقة اكتب: اعتمد التعديل {pending_id}')

    def approve_file_edit(self, pending_id: str) -> str:
        pending = self.state.setdefault('pending_edits', {})
        item = pending.get(pending_id.strip())
        if not item: return 'معرّف التعديل غير موجود أو انتهت صلاحيته.'
        target = Path(item['path']).resolve()
        if not target.is_file(): return 'الملف لم يعد موجودًا؛ ألغيت عملية التعديل.'
        current_hash = hashlib.sha256(target.read_bytes()).hexdigest()
        if current_hash != item['sha256']:
            pending.pop(pending_id.strip(), None); self._save()
            return 'تغير الملف منذ المعاينة؛ ألغيت التعديل لتجنب الكتابة فوق تغييرات أحدث.'
        gates = self.state.setdefault('permission_gates', {})
        if not gates.get('file_edit', False): return 'التعديل ممنوع افتراضيًا. اسمح به أولًا باستخدام: الصلاحية تعديل ملفات سماح.'
        try:
            luna_gate.require('fs_write', f'edit file: {target}', origin='user')
        except PermissionDenied as gate_error:
            return f'رُفض بواسطة نظام الصلاحيات المركزية: {gate_error}'
        try:
            backup_dir = self.data_dir / 'edit_backups'; backup_dir.mkdir(parents=True, exist_ok=True)
            backup = backup_dir / f'{target.name}.{pending_id}.bak'
            shutil.copy2(target, backup)
            original = target.read_text(encoding='utf-8')
            updated = original.replace(item['old_text'], item['new_text'], 1)
            fd, temp_name = tempfile.mkstemp(prefix='loky_edit_', suffix='.tmp', dir=str(target.parent))
            try:
                with os.fdopen(fd, 'w', encoding='utf-8', newline='') as stream:
                    stream.write(updated); stream.flush(); os.fsync(stream.fileno())
                os.replace(temp_name, target)
            finally:
                try: os.unlink(temp_name)
                except OSError: pass
            pending.pop(pending_id.strip(), None); self._save()
            return f'تم تطبيق التعديل بعد الموافقة.\nالنسخة الاحتياطية: {backup}'
        except Exception as exc:
            return f'تعذر تطبيق التعديل: {exc}'



    def run_project_tests(self, folder: str, timeout_seconds: int = 90) -> str:
        """Run an explicitly requested unittest suite against a disposable project copy."""
        root = Path(folder.strip().strip('"')).expanduser().resolve()
        tests_dir = root / 'tests'
        if not root.is_dir() or not tests_dir.is_dir():
            return 'لم أجد مجلد tests داخل المشروع المحدد.'
        ignored = shutil.ignore_patterns('.env', '.venv', 'venv', '.git', '__pycache__',
                                         'node_modules', 'backups', 'lok_data', '*.pyc',
                                         '*.zip', 'memory.json', 'chat_history.json',
                                         'reminders.json', 'audit_log.jsonl')
        try:
            with tempfile.TemporaryDirectory(prefix='loky_test_copy_') as temp:
                sandbox = Path(temp) / root.name
                shutil.copytree(root, sandbox, ignore=ignored, symlinks=True)
                env = os.environ.copy()
                env.pop('GROQ_API_KEY', None)
                env['PYTHONPATH'] = str(sandbox)
                result = subprocess.run(
                    [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                    cwd=str(sandbox), env=env, capture_output=True, text=True,
                    timeout=max(10, min(int(timeout_seconds), 180)), check=False, shell=False
                )
                output = ((result.stdout or '') + '\n' + (result.stderr or '')).strip()
                summary = 'نجحت الاختبارات.' if result.returncode == 0 else f'فشلت الاختبارات برمز خروج {result.returncode}.'
                return (f'نتيجة الاختبارات على نسخة مؤقتة من المشروع: {summary}\n'
                        + (output[-10000:] if output else 'لم يرجع الاختبار تفاصيل إضافية.')
                        + '\n\nالتشغيل تم على نسخة مؤقتة، وليس داخل مجلد المشروع الأصلي. هذه ليست عزلة أمنية على مستوى نظام التشغيل؛ لا تشغّل اختبارات من مصدر غير موثوق.')
        except subprocess.TimeoutExpired:
            return 'انتهت مهلة الاختبارات؛ أوقفت العملية بعد الحد المحدد.'
        except Exception as exc:
            return f'تعذر تشغيل الاختبارات في النسخة المؤقتة: {exc}'

    def audit_project(self, folder: str) -> str:
        root = Path(folder.strip().strip('"')).expanduser().resolve()
        if not root.is_dir(): return 'مجلد المشروع غير موجود.'
        ignored = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', 'dist', 'build'}
        python_files = []
        for current, dirs, files in os.walk(root):
            dirs[:] = [name for name in dirs if name not in ignored]
            for name in files:
                if name.lower().endswith('.py'):
                    python_files.append(Path(current) / name)
                    if len(python_files) >= 300: break
            if len(python_files) >= 300: break
        syntax_errors = []
        risky_patterns = []
        for path in python_files:
            try:
                source = path.read_text(encoding='utf-8', errors='replace')
                ast.parse(source, filename=str(path))
                for line_no, line in enumerate(source.splitlines(), 1):
                    if re.search(r'\beval\s*\(|\bexec\s*\(|shell\s*=\s*True|os\.system\s*\(', line):
                        risky_patterns.append(f'{path}:{line_no}: راجع استخدام {line.strip()[:120]}')
            except SyntaxError as exc:
                syntax_errors.append(f'{path}:{exc.lineno}: {exc.msg}')
            except OSError as exc:
                syntax_errors.append(f'{path}: تعذر القراءة ({exc})')
        return (f'تقرير فحص مشروع ثابت: {root}\nملفات Python المفحوصة: {len(python_files)}\n'
                f'أخطاء الصياغة: {len(syntax_errors)}\nمؤشرات تحتاج مراجعة يدوية: {len(risky_patterns)}\n\n'
                + ('أخطاء الصياغة:\n' + '\n'.join(syntax_errors[:30]) + '\n\n' if syntax_errors else '')
                + ('مؤشرات الكود:\n' + '\n'.join(risky_patterns[:30]) if risky_patterns else 'لم تظهر الأنماط المحددة.')
                + '\n\nهذا فحص ساكن لا يشغّل الملفات ولا يثبت خلو المشروع من الثغرات.')

    def sandbox_check(self, path: str) -> str:
        p=Path(path.strip().strip('"')).expanduser().resolve()
        if not p.is_file(): return 'الملف غير موجود.'
        if p.suffix.lower()=='.py':
            try: ast.parse(p.read_text(encoding='utf-8',errors='replace'),filename=str(p)); return 'نجح فحص الصياغة AST. لم يتم تشغيل الكود.'
            except SyntaxError as e: return f'خطأ صياغة في السطر {e.lineno}: {e.msg}'
        if p.suffix.lower()=='.zip':
            try:
                with zipfile.ZipFile(p) as z:
                    bad=[n for n in z.namelist() if Path(n).is_absolute() or '..' in Path(n).parts]
                    return 'الأرشيف سليم بنيويًا مبدئيًا.' if not bad else 'تحذير: يحتوي الأرشيف على مسارات غير آمنة.'
            except zipfile.BadZipFile: return 'ملف ZIP تالف أو غير صالح.'
        return 'الفحص الآمن الحالي يدعم ملفات Python وZIP فقط.'

    def learning_path(self, goal: str) -> str:
        if not goal.strip():
            rows = self.state.get('learning_paths', [])
            if not rows: return 'لا توجد خطة تعلم. استخدم: أنشئ خطة تعلم [هدفك].'
            output = []
            for i, plan in enumerate(rows, 1):
                steps = plan.get('steps', [])
                done = sum(1 for step in steps if step.get('done'))
                next_step = next((step.get('title') for step in steps if not step.get('done')), 'اكتملت جميع الخطوات')
                output.append(f"{i}. {plan['goal']} — {done}/{len(steps)} — الخطوة التالية: {next_step}")
            return '\n'.join(output)
        goal = goal[:300]
        lowered = goal.casefold()
        if any(term in lowered for term in ('python', 'بايثون', 'برمجة')):
            steps = ['تثبيت الأدوات وتجهيز بيئة العمل', 'المتغيرات وأنواع البيانات', 'الشروط والحلقات', 'الدوال وتقسيم البرنامج', 'القوائم والقواميس', 'قراءة وكتابة الملفات', 'معالجة الأخطاء', 'مشروع تطبيقي صغير']
        elif any(term in lowered for term in ('انجليزي', 'إنجليزي', 'english', 'لغة')):
            steps = ['تحديد المستوى والهدف', 'مفردات يومية أساسية', 'قواعد الجمل البسيطة', 'الاستماع والتكرار', 'قراءة نص قصير', 'كتابة فقرة قصيرة', 'محادثة وتقييم أسبوعي']
        elif any(term in lowered for term in ('رياضيات', 'math', 'جبر', 'هندسة')):
            steps = ['تحديد الفروع ونقاط الضعف', 'مراجعة المفاهيم الأساسية', 'حل أمثلة موجهة', 'حل مسائل متوسطة', 'مسائل متنوعة بزمن', 'اختبار قصير وتحليل الأخطاء']
        else:
            steps = ['تحديد المستوى والنتيجة المطلوبة', 'جمع المصادر الأساسية', 'تعلم المفاهيم الأولى', 'تطبيق عملي أول', 'مراجعة الأخطاء والفجوات', 'مشروع أو اختبار نهائي', 'تقييم وتحديث الخطة']
        rows = self.state.setdefault('learning_paths', [])
        rows.append({'goal': goal, 'status': 'جديدة', 'created_at': self._now(),
                     'steps': [{'title': title, 'done': False} for title in steps]})
        self._save()
        return f"تم إنشاء خطة تعلم: {goal}\n" + '\n'.join(f'{i}. {step}' for i, step in enumerate(steps, 1)) + '\nلتسجيل الإنجاز: أكملت خطة 1 خطوة [اسم الخطوة].'

    def mission(self, tasks: list[dict] | None = None) -> str:
        tasks = tasks or []
        pending = [x for x in tasks if isinstance(x, dict) and not x.get('done')]
        jobs = self.state.get('background_jobs', [])
        active_jobs = [x for x in jobs if x.get('status') in {'queued', 'running'}]
        learning = self.state.get('learning_paths', [])
        learning_active = [x for x in learning if x.get('status') != 'مكتملة']
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.15)
            ram = psutil.virtual_memory().percent
            system_line = f'حالة الجهاز: CPU {cpu:.0f}% | RAM {ram:.0f}%'
        except Exception:
            system_line = 'حالة الجهاز: تعذر جمع المؤشرات.'
        lines = [f"إحاطة LOKY — {datetime.now().strftime('%Y-%m-%d %H:%M')}", system_line,
                 f'المهام المعلقة: {len(pending)}', f'المهام الخلفية النشطة: {len(active_jobs)}',
                 f'خطط التعلم قيد التنفيذ: {len(learning_active)}',
                 f"وضع الخصوصية: {self.state.get('privacy_mode', 'normal')}"]
        if pending: lines.append('المهام القادمة:\n' + '\n'.join('• ' + str(x.get('title', 'مهمة')) for x in pending[:8]))
        if active_jobs: lines.append('المهام الخلفية:\n' + '\n'.join('• ' + str(x.get('id')) + ' — ' + str(x.get('status')) for x in active_jobs[:5]))
        if learning_active: lines.append('التعلم:\n' + '\n'.join('• ' + str(x.get('goal')) for x in learning_active[:5]))
        return '\n'.join(lines)

    def analytics(self) -> str:
        p=self.root/'audit_log.jsonl'; counts={}
        try:
            with p.open(encoding='utf-8') as f:
                for line in f:
                    try:
                        event=str(json.loads(line).get('event','unknown')); counts[event]=counts.get(event,0)+1
                    except Exception: pass
        except OSError: pass
        return 'إحصائيات الاستخدام المحلية (أعداد الأحداث فقط):\n'+('\n'.join(f'• {k}: {v}' for k,v in sorted(counts.items(),key=lambda x:-x[1])[:15]) if counts else 'لا توجد بيانات كافية بعد.')

    def _reason_with_model(self, subject: str, mode: str, api_key: str | None) -> str | None:
        if not api_key: return None
        try:
            from groq import Groq
            if mode == 'multi':
                instruction = ('حلل الموضوع من زوايا عملية ومالية وتقنية ومخاطر ووقت وأثر طويل المدى. '
                               'افصل الحقائق التي ذكرها المستخدم عن الافتراضات، واذكر المعلومات الناقصة ولا تخترع بيانات.')
            else:
                instruction = ('ابنِ محاكاة قرار بثلاثة سيناريوهات: متفائل ومرجح ومتحفظ. '
                               'استخرج الافتراضات، العوامل الحساسة، مؤشرات النجاح، وحد التوقف، وتجربة صغيرة قابلة للعكس. '
                               'لا تقدم احتمالات رقمية ما لم تتوفر بيانات تبررها.')
            client = Groq(api_key=api_key, timeout=60, max_retries=1)
            result = client.chat.completions.create(
                model='openai/gpt-oss-20b',
                messages=[{'role': 'system', 'content': 'أنت محلل قرارات. كن دقيقًا، لا تختلق حقائق، وصرّح بعدم اليقين.'},
                          {'role': 'user', 'content': instruction + '\n\nالموضوع/القرار:\n' + subject[:6000]}],
                temperature=0.25, max_completion_tokens=1400)
            return result.choices[0].message.content.strip()
        except Exception as exc:
            return f'تعذر تشغيل التحليل المتقدم؛ سأعرض إطارًا محليًا بدلًا منه. السبب: {type(exc).__name__}: {exc}'

    def multi_view(self, subject: str, api_key: str | None = None) -> str:
        modeled = self._reason_with_model(subject, 'multi', api_key)
        if modeled: return 'مراجعة متعددة المنظورات:\n' + modeled
        return (f'مراجعة متعددة الزوايا: {subject}\n\n1) منظور عملي: ما النتيجة المطلوبة وما الموارد؟\n'
                '2) منظور مالي: ما التكلفة المباشرة والمخفية؟\n3) منظور المخاطر: ما أسوأ احتمال وكيف نقلله؟\n'
                '4) منظور الوقت: ما الذي يمكن تجربته أولًا بأقل التزام؟\n5) منظور طويل المدى: هل القرار قابل للعكس؟\n\n'
                'أضف الميزانية والبدائل والقيود للحصول على تحليل أدق. هذا إطار محلي وليس تحققًا من الحقائق.')

    def simulate(self, decision: str, api_key: str | None = None) -> str:
        modeled = self._reason_with_model(decision, 'simulate', api_key)
        if modeled: return 'محاكاة السيناريوهات:\n' + modeled
        return (f'محاكاة قرار: {decision}\n\n• أفضل حالة: تحقق الهدف مع تكلفة ووقت أقل من المتوقع.\n'
                '• الحالة المرجحة: تظهر عقبات عادية ويحتاج التنفيذ إلى تعديل.\n'
                '• أسوأ حالة: خسارة وقت/مال أو فشل الخطة؛ ضع حد توقف مسبقًا.\n'
                '• اختبار منخفض المخاطر: جرّب نسخة صغيرة قابلة للعكس قبل الالتزام الكامل.\n\n'
                'النتائج افتراضية وليست تنبؤًا مؤكدًا. أضف البدائل والتكاليف والمدة للحصول على محاكاة مفصلة.')


    def next_action(self, tasks: list[dict] | None = None) -> str:
        tasks = tasks or []
        pending = [x for x in tasks if isinstance(x, dict) and not x.get('done')]
        if pending:
            item = pending[0]
            return 'اقتراحي للخطوة التالية: ابدأ بالمهمة المعلقة «' + str(item.get('title', 'مهمة')) + '».\nيمكنك طلب: اعرض المهام، لتفاصيل أكثر.'
        for index, plan in enumerate(self.state.get('learning_paths', []), 1):
            if plan.get('status') == 'مكتملة': continue
            step = next((x.get('title') for x in plan.get('steps', []) if not x.get('done')), None)
            if step:
                return f"اقتراحي: أكمل الخطوة «{step}» من خطة «{plan.get('goal')}» (الخطة رقم {index})."
        active = [x for x in self.state.get('background_jobs', []) if x.get('status') in {'queued', 'running'}]
        if active: return f"هناك {len(active)} مهمة خلفية جارية. راجعها بالأمر: حالة المهام الخلفية."
        return 'لا توجد مهمة عاجلة واضحة. اختر هدفًا واحدًا صغيرًا، وسأساعدك في تحويله إلى خطوات قابلة للقياس.'

    def proactive_hint(self, text: str) -> str:
        hints=[]
        low=text.lower()
        if any(x in low for x in ['خطأ','error','مش شغال','لا يعمل']): hints.append('أقدر أبدأ بتشخيص الخطأ من نصه وسجل التشغيل.')
        if any(x in low for x in ['مشروع','كود','python','بايثون']): hints.append('يمكن فحص الصياغة وإنشاء نسخة احتياطية قبل التعديل.')
        if any(x in low for x in ['امتحان','مذاكرة','تعلم']): hints.append('يمكن تقسيم الهدف إلى خطة قصيرة ومهام قابلة للقياس.')
        return 'اقتراح سياقي: '+' '.join(hints) if hints else ''

    def background_job(self, kind: str, path: str) -> str:
        p=Path(path.strip().strip('"')).expanduser().resolve()
        if not p.exists(): return 'المسار غير موجود.'
        if kind=='hash':
            if not p.is_file(): return 'حدد ملفًا وليس مجلدًا.'
            digest=hashlib.sha256()
            with p.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(chunk)
            return f'SHA-256: {digest.hexdigest()}'
        if kind=='list':
            if not p.is_dir(): return 'حدد مجلدًا.'
            files=sum(1 for x in p.rglob('*') if x.is_file())
            return f'اكتمل جرد المجلد: {files} ملفًا. لم يتم تعديل أي شيء.'
        return 'نوع المهمة غير مدعوم.'


    def start_background_job(self, kind: str, path: str) -> str:
        """Run a bounded read-only job and track its worker for orderly shutdown."""
        if kind not in {'hash', 'list'}:
            return 'نوع المهمة غير مدعوم.'
        target = Path(path.strip().strip('"')).expanduser().resolve()
        if not target.exists():
            return 'المسار غير موجود.'
        if kind == 'hash' and not target.is_file():
            return 'حدد ملفًا وليس مجلدًا.'
        if kind == 'list' and not target.is_dir():
            return 'حدد مجلدًا.'
        with self._jobs_lock:
            if self._closed or self._closing:
                return 'لا يمكن بدء مهمة جديدة أثناء إغلاق LOKY.'
            job_id = uuid.uuid4().hex[:8]
            record = {'id': job_id, 'kind': kind, 'path': str(target),
                      'status': 'queued', 'created_at': self._now(), 'result': ''}
            with self._lock:
                jobs = self.state.setdefault('background_jobs', [])
                jobs.append(record)
                self.state['background_jobs'] = jobs[-100:]
                self._save()

            def update_record(status: str, result: str = '') -> None:
                # Serialize state mutation and persistence. A closed suite never
                # recreates its data directory after its owner has shut it down.
                with self._jobs_lock:
                    if self._closed:
                        return
                    with self._lock:
                        for item in self.state.get('background_jobs', []):
                            if item.get('id') == job_id:
                                item['status'] = status
                                if result:
                                    item['result'] = result[:3000]
                                if status in {'completed', 'failed'}:
                                    item['finished_at'] = self._now()
                                break
                        self._save()

            def worker() -> None:
                update_record('running')
                try:
                    result = self.background_job(kind, str(target))
                    update_record('completed', result)
                except Exception as exc:
                    update_record('failed', f'{type(exc).__name__}: {exc}')
                finally:
                    with self._jobs_lock:
                        self._job_threads.pop(job_id, None)

            thread = threading.Thread(target=worker, name=f'LOKY-job-{job_id}', daemon=True)
            self._job_threads[job_id] = thread
            thread.start()
        return f'بدأت المهمة الخلفية {job_id}. اعرض حالتها بالأمر: حالة المهام الخلفية.'

    def shutdown_background_jobs(self, timeout: float = 2.0) -> None:
        """Prevent new jobs and wait briefly for active read-only workers."""
        with self._jobs_lock:
            self._closing = True
            threads = list(self._job_threads.values())
        deadline = time.monotonic() + max(0.0, timeout)
        current = threading.current_thread()
        for thread in threads:
            if thread is current:
                continue
            thread.join(max(0.0, deadline - time.monotonic()))
        with self._jobs_lock:
            self._closed = True
            unfinished = {job_id for job_id, thread in self._job_threads.items() if thread.is_alive()}
            if unfinished:
                with self._lock:
                    for item in self.state.get('background_jobs', []):
                        if item.get('id') in unfinished and item.get('status') in {'queued', 'running'}:
                            item['status'] = 'interrupted'
                            item['result'] = 'توقف انتظار الإغلاق قبل اكتمال المهمة؛ لم يتم حذف ملفات المصدر أو تعديلها.'
                    self._save()

    def background_jobs_report(self) -> str:
        jobs = self.state.get('background_jobs', [])
        if not jobs: return 'لا توجد مهام خلفية مسجلة.'
        labels = {'queued': 'في الانتظار', 'running': 'قيد التنفيذ', 'completed': 'مكتملة', 'failed': 'فشلت', 'interrupted': 'توقفت أثناء الإغلاق'}
        return '\n\n'.join(
            f"{x.get('id')} — {labels.get(x.get('status'), x.get('status'))}\n"
            f"النوع: {x.get('kind')} | المسار: {x.get('path')}\n{x.get('result', '')}"
            for x in jobs[-10:][::-1])


    def analyze_media(self, path: str, question: str = 'صف ما يظهر واذكر التفاصيل المهمة.', api_key: str | None = None, system: str | None = None) -> str:
        """Semantic image/video analysis through Groq Qwen vision; uploads only on explicit command."""
        import base64
        import mimetypes
        source = Path(path.strip().strip('"')).expanduser().resolve()
        if not source.is_file(): return 'الملف غير موجود.'
        if source.stat().st_size > 100 * 1024 * 1024:
            return 'حجم الملف يتجاوز الحد المحلي البالغ 100 ميجابايت.'
        if not api_key: return 'تحليل المحتوى بصريًا يحتاج GROQ_API_KEY، ولن أكتفي بادعاء أنني فهمت الصورة.'
        image_paths: list[Path] = []
        temp_context = None
        ext = source.suffix.lower()
        if ext in {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff', '.gif'}:
            image_paths = [source]
        elif ext in {'.mp4', '.mkv', '.mov', '.avi', '.webm'}:
            ffmpeg = shutil.which('ffmpeg'); ffprobe = shutil.which('ffprobe')
            if not ffmpeg or not ffprobe:
                missing = [n for n, exe in (('FFmpeg', ffmpeg), ('FFprobe', ffprobe)) if not exe]
                return ('تحليل الفيديو يحتاج ' + ' و'.join(missing) + ' وإضافته إلى PATH. '
                        'على Windows: شغّل «winget install --id Gyan.FFmpeg» ثم أعد فتح البرنامج، '
                        'أو حمّله من https://www.gyan.dev/ffmpeg/builds/ وأضف مجلد bin إلى PATH، '
                        'ثم تحقق بالأمر «ffmpeg -version» قبل إعادة المحاولة.')
            try:
                probe = subprocess.run([ffprobe, '-v', 'error', '-show_entries', 'format=duration',
                                        '-of', 'default=noprint_wrappers=1:nokey=1', str(source)],
                                       capture_output=True, text=True, timeout=20, shell=False)
                duration = float(probe.stdout.strip())
                if duration <= 0: return 'تعذر تحديد مدة الفيديو.'
                import tempfile as _tempfile
                temp_context = _tempfile.TemporaryDirectory(prefix='loky_frames_')
                frame_dir = Path(temp_context.name)
                for index, fraction in enumerate((0.1, 0.5, 0.9), 1):
                    frame = frame_dir / f'frame_{index}.jpg'
                    stamp = max(0.0, min(duration - 0.05, duration * fraction))
                    run = subprocess.run([ffmpeg, '-hide_banner', '-loglevel', 'error', '-ss', str(stamp),
                                          '-i', str(source), '-frames:v', '1', '-vf', 'scale=1280:-2',
                                          '-q:v', '5', str(frame)], capture_output=True, timeout=30, shell=False)
                    if run.returncode == 0 and frame.is_file(): image_paths.append(frame)
                if not image_paths: return 'لم أتمكن من استخراج إطارات من الفيديو.'
            except Exception as exc:
                return f'تعذر تجهيز إطارات الفيديو: {exc}'
        else:
            return 'الصيغ المدعومة للتحليل: JPG وPNG وWEBP وBMP وMP4 وMKV وMOV وAVI وWEBM.'
        try:
            from groq import Groq
            content = [{'type': 'text', 'text': question[:2000]}]
            for image_path in image_paths[:3]:
                payload = image_path.read_bytes()
                if len(payload) > 20 * 1024 * 1024:
                    try:
                        from PIL import Image
                        import io
                        with Image.open(image_path) as im:
                            im.thumbnail((1600, 1600))
                            buffer = io.BytesIO(); im.convert('RGB').save(buffer, format='JPEG', quality=78, optimize=True)
                            payload = buffer.getvalue(); mime = 'image/jpeg'
                    except Exception:
                        return f'الصورة {image_path.name} أكبر من حد 20 ميجابايت ولا يمكن ضغطها.'
                else:
                    mime = mimetypes.guess_type(image_path.name)[0] or 'image/jpeg'
                    if mime in {'image/bmp', 'image/tiff', 'image/gif'}:
                        try:
                            from PIL import Image
                            import io
                            with Image.open(image_path) as im:
                                im.thumbnail((2000, 2000))
                                buffer = io.BytesIO(); im.convert('RGB').save(buffer, format='JPEG', quality=84, optimize=True)
                                payload = buffer.getvalue(); mime = 'image/jpeg'
                        except Exception as exc:
                            return f'تعذر تحويل الصورة إلى JPEG متوافق مع نموذج الرؤية: {exc}'
                encoded = base64.b64encode(payload).decode('ascii')
                content.append({'type': 'image_url', 'image_url': {'url': f'data:{mime};base64,{encoded}'}})
            client = Groq(api_key=api_key, timeout=90, max_retries=1)
            completion = client.chat.completions.create(
                model=os.getenv('LOKY_VISION_MODEL', 'qwen/qwen3.8-27b'),
                messages=([{'role': 'system', 'content': system[:6000]}] if system else []) + [{'role': 'user', 'content': content}],
                temperature=0.4 if system else 0.2, max_completion_tokens=1200)
            answer = completion.choices[0].message.content or 'لم يُرجع نموذج الرؤية وصفًا.'
            return answer.strip() if system else 'تحليل بصري عبر نموذج الرؤية:\n' + answer.strip()
        except Exception as exc:
            return f'فشل التحليل البصري عبر Groq: {type(exc).__name__}: {exc}'
        finally:
            if temp_context is not None: temp_context.cleanup()

    def image_video_info(self, path: str) -> str:
        p=Path(path.strip().strip('"')).expanduser().resolve()
        if not p.is_file(): return 'الملف غير موجود.'
        ext=p.suffix.lower(); size=p.stat().st_size
        if ext in {'.jpg','.jpeg','.png','.webp','.bmp','.gif'}:
            try:
                from PIL import Image
                with Image.open(p) as im: return f'معلومات الصورة: {p.name}\nالأبعاد: {im.width}×{im.height}\nالصيغة: {im.format}\nالحجم: {size:,} بايت. هذا فحص بيانات وصفية، وليس فهمًا بصريًا لمحتوى الصورة.'
            except ImportError: return 'قراءة أبعاد الصورة تحتاج Pillow.'
            except Exception as e: return f'تعذر قراءة الصورة: {e}'
        if ext in {'.mp4','.mkv','.mov','.avi','.webm'}:
            ff=shutil.which('ffprobe')
            if not ff:return f'الفيديو: {p.name} ({size:,} بايت). لتحليل المدة والترميز ثبّت FFmpeg وأضف ffprobe إلى PATH.'
            try:
                r=subprocess.run([ff,'-v','error','-show_entries','format=duration:stream=codec_name,width,height','-of','json',str(p)],capture_output=True,text=True,timeout=20,shell=False)
                if r.returncode==0:return 'بيانات الفيديو:\n'+r.stdout[:3000]
                return 'تعذر قراءة بيانات الفيديو.'
            except Exception as e:return f'تعذر فحص الفيديو: {e}'
        return 'الصيغ المدعومة: صور JPG/PNG/WEBP/GIF وفيديو MP4/MKV/MOV/AVI/WEBM.'


    def verify_source(self, url: str) -> str:
        """Check URL reachability and basic TLS/HTTP metadata; not content truth."""
        from urllib.parse import urlparse
        from urllib.request import Request, build_opener, HTTPRedirectHandler
        from urllib.error import HTTPError
        import socket
        parsed = urlparse(url.strip())
        if parsed.scheme not in {'http', 'https'} or not parsed.hostname:
            return 'الرابط غير صالح؛ استخدم http أو https.'
        try:
            # Reject local/private targets to avoid probing the user's own network.
            addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == 'https' else 80), type=socket.SOCK_STREAM)}
            import ipaddress
            if any(not ipaddress.ip_address(addr).is_global for addr in addresses):
                return 'تم رفض الرابط لأنه يشير إلى عنوان شبكة محلية أو غير عام.'
            class NoRedirect(HTTPRedirectHandler):
                def redirect_request(self, req, fp, code, msg, headers, newurl):
                    return None
            opener = build_opener(NoRedirect)
            req = Request(url.strip(), headers={'User-Agent': 'LOKY-Link-Checker/1.0'}, method='HEAD')
            try:
                with opener.open(req, timeout=8) as response:
                    status = response.status
                    final_url = response.geturl()
                    content_type = response.headers.get('Content-Type', 'غير معروف')
            except HTTPError as head_error:
                # Retry GET only when HEAD is unsupported; record other HTTP responses.
                code = head_error.code
                if code in {405, 501}:
                    req = Request(url.strip(), headers={'User-Agent': 'LOKY-Link-Checker/1.0'}, method='GET')
                    try:
                        with opener.open(req, timeout=8) as response:
                            status = response.status
                            final_url = response.geturl()
                            content_type = response.headers.get('Content-Type', 'غير معروف')
                    except HTTPError as get_error:
                        status = get_error.code
                        final_url = get_error.geturl()
                        content_type = get_error.headers.get('Content-Type', 'غير معروف')
                else:
                    status = code
                    final_url = head_error.geturl()
                    content_type = head_error.headers.get('Content-Type', 'غير معروف')
            rows = self.state.setdefault('sources', [])
            rows.append({'url': url.strip(), 'final_url': final_url, 'status_code': status,
                         'content_type': content_type, 'reachable': 200 <= status < 400, 'http_ok': 200 <= status < 300,
                         'checked_at': self._now()})
            self.state['sources'] = rows[-500:]; self._save()
            return (f'فحص الاتصال: HTTP {status}\nالوجهة النهائية: {final_url}\nنوع المحتوى: {content_type}\n'
                    'هذا يثبت إمكانية الوصول فقط، ولا يثبت صحة المعلومات أو موثوقية الناشر.')
        except Exception as exc:
            return f'تعذر التحقق من إمكانية الوصول: {type(exc).__name__}: {exc}'

    def index_knowledge(self, folder: str) -> str:
        try:
            from lok_capabilities import LocalKnowledgeBase
            result = LocalKnowledgeBase(self.root).index_folder(folder)
            return f"تم فهرسة {result['files']} ملفًا محليًا ({result['characters']:,} حرف). استخدم: ابحث في المعرفة [كلمات البحث]."
        except Exception as exc:
            return f'تعذر فهرسة المجلد: {exc}'

    def search_knowledge(self, query: str) -> str:
        try:
            from lok_capabilities import LocalKnowledgeBase
            rows = LocalKnowledgeBase(self.root).search(query, limit=8)
            if not rows: return 'لم أعثر على نتائج في الفهرس المحلي. افهرس مجلدًا أولًا.'
            return 'نتائج قاعدة المعرفة المحلية:\n' + '\n\n'.join(
                f"• {row['path']}\n{row['excerpt'][:650]}" for row in rows)
        except Exception as exc:
            return f'تعذر البحث في المعرفة: {exc}'

    # خطاف اختياري: تُسجِّل قرارات المستخدم المباشر في المدير المركزي (يُضبط من main.py).
    # لا تستدعي وحدات core وحدات integration — الاتجاه الصحيح: main يضبط هذا الخطاف.
    _central_permission_sync = None

    @classmethod
    def set_central_permission_sync(cls, fn) -> None:
        cls._central_permission_sync = fn

    def permission(self, action: str | None = None, decision: str | None = None) -> str:
        gates = self.state.setdefault('permission_gates', {})
        allowed = {'إنشاء ملفات': 'file_create', 'تعديل ملفات': 'file_edit',
                   'تشغيل برامج': 'launch_apps', 'أتمتة النوافذ': 'window_automation',
                   'تشغيل سير العمل': 'workflow_automation', 'ماوس وكيبورد': 'mouse_keyboard', 'تحكم كامل بالجهاز': 'computer_agent', 'رؤية الشاشة': 'screen_view', 'استخدام الكاميرا': 'camera_capture',
                   'وصول الإنترنت': 'web_access'}
        default_on = {'web_access'}  # قراءة/بحث فقط؛ يمكن منعه بالأمر: الصلاحية وصول الإنترنت منع
        if action and decision:
            key = allowed.get(action.strip())
            if not key: return 'الإجراءات: إنشاء ملفات، تعديل ملفات، تشغيل برامج، أتمتة النوافذ، تشغيل سير العمل، ماوس وكيبورد، تحكم كامل بالجهاز، رؤية الشاشة، استخدام الكاميرا، وصول الإنترنت.'
            if decision not in {'سماح', 'منع'}: return 'استخدم سماح أو منع.'
            gates[key] = decision == 'سماح'; self._save()
            if self._central_permission_sync is not None:
                # تسجيل قرار المستخدم في المدير المركزي — فشل المزامنة لا يُكتم:
                # الباك يُدقِّق، وأي استثناء هنا يمنع الإبلاغ الخاطئ بالنجاح.
                self._central_permission_sync(key, gates[key])
            return f"تم {'السماح' if gates[key] else 'المنع'} لإجراء: {action}. ستظل الموافقة اللحظية مطلوبة للإجراءات الحساسة."
        return 'حالة الصلاحيات:\n' + '\n'.join(
            f"• {label}: {'مسموح مبدئيًا' if gates.get(key, key in default_on) else 'ممنوع افتراضيًا'}"
            for label, key in allowed.items())

    def learning_progress(self, goal_index: int, step: str, done: bool = True) -> str:
        rows = self.state.setdefault('learning_paths', [])
        if goal_index < 1 or goal_index > len(rows): return 'رقم الخطة غير موجود.'
        plan = rows[goal_index - 1]
        steps = plan.setdefault('steps', [])
        entry = next((x for x in steps if x.get('title') == step), None)
        if entry is None:
            entry = {'title': step, 'done': bool(done), 'updated_at': self._now()}; steps.append(entry)
        else:
            entry['done'] = bool(done); entry['updated_at'] = self._now()
        completed = sum(1 for x in steps if x.get('done'))
        plan['status'] = 'قيد التنفيذ' if completed < len(steps) else 'مكتملة'
        self._save()
        return f"الخطة {goal_index}: {plan['goal']}\nالتقدم: {completed}/{len(steps)} خطوات مكتملة."

    def file_scan(self, path: str) -> str:
        try:
            from lok_capabilities import FileSafetyInspector
            result = FileSafetyInspector.inspect(path)
            return (f"فحص الملف: {result['name']}\nالحجم: {result['size']:,} بايت\n"
                    f"SHA-256: {result['sha256']}\nالتقييم: {result['verdict']}\n"
                    + ('\n'.join('⚠ ' + x for x in result['flags']) if result['flags'] else 'لم تظهر مؤشرات بنيوية واضحة.')
                    + '\nهذا فحص أولي وليس مضاد فيروسات.')
        except Exception as exc:
            return f'تعذر فحص الملف: {exc}'

    def process_report(self) -> str:
        try:
            from lok_capabilities import ProcessMonitor
            rows = ProcessMonitor.suspicious_indicators()
            if not rows: return 'لم تظهر مؤشرات شائعة في قائمة العمليات الحالية. هذا لا يثبت خلو الجهاز من البرمجيات الضارة.'
            return 'مؤشرات عمليات تستحق المراجعة (ليست حكمًا بأنها برمجيات ضارة):\n' + '\n'.join(
                f"• {x['name']} (PID {x['pid']}) — {'؛ '.join(x['reasons'])}" for x in rows)
        except Exception as exc:
            return f'تعذر فحص مؤشرات العمليات: {exc}'

    def screen_ocr(self) -> str:
        try:
            from lok_capabilities import ScreenReader
            result = ScreenReader.capture_text()
            return 'النص المستخرج من لقطة الشاشة الحالية:\n' + (result.strip() or 'لم يتم العثور على نص واضح.')
        except ImportError as exc:
            return f'قراءة الشاشة تحتاج مكونات إضافية (mss وPillow وpytesseract وTesseract OCR): {exc}'
        except Exception as exc:
            return f'تعذر قراءة الشاشة: {exc}'


    def camera_capture_analysis(self, question: str, api_key: str | None = None) -> str:
        """Capture one frame only after explicit user command and analyze it remotely."""
        if not self.state.setdefault('permission_gates', {}).get('camera_capture', False):
            return 'استخدام الكاميرا ممنوع افتراضيًا. اسمح به باستخدام: الصلاحية استخدام الكاميرا سماح.'
        if not api_key:
            return 'تحليل الكاميرا يحتاج مفتاح Groq API؛ لم يتم تشغيل الكاميرا.'
        temp_path = None
        capture = None
        try:
            import cv2
            import tempfile as _tempfile
            capture = cv2.VideoCapture(0)
            if not capture.isOpened():
                return 'تعذر فتح الكاميرا؛ تحقق من توصيلها وصلاحيات Windows.'
            ok, frame = capture.read()
            if not ok or frame is None:
                return 'لم أتمكن من التقاط صورة من الكاميرا.'
            fd, name = _tempfile.mkstemp(prefix='loky_camera_', suffix='.jpg')
            os.close(fd)
            temp_path = Path(name)
            if not cv2.imwrite(str(temp_path), frame):
                temp_path.unlink(missing_ok=True)
                return 'تعذر حفظ إطار الكاميرا المؤقت للتحليل.'
        except ImportError:
            return 'تحليل الكاميرا يحتاج تثبيت OpenCV (opencv-python).'
        except Exception as exc:
            return f'تعذر التقاط صورة الكاميرا: {type(exc).__name__}: {exc}'
        finally:
            if capture is not None:
                try: capture.release()
                except Exception: pass
        try:
            return self.analyze_media(str(temp_path), question or 'صف ما يظهر في إطار الكاميرا.', api_key)
        finally:
            if temp_path is not None:
                try: temp_path.unlink(missing_ok=True)
                except OSError: pass

    def analyze_screen(self, question: str, api_key: str | None = None) -> str:
        """Capture one screenshot only after an explicit command and send it for vision analysis."""
        try:
            import tempfile as _tempfile
            import mss
            from PIL import Image
            with mss.mss() as capture:
                monitor = capture.monitors[1]
                shot = capture.grab(monitor)
                image = Image.frombytes('RGB', shot.size, shot.rgb)
                with _tempfile.NamedTemporaryFile(prefix='loky_screen_', suffix='.jpg', delete=False) as handle:
                    temp_path = Path(handle.name)
                image.thumbnail((1600, 1600))
                image.save(temp_path, format='JPEG', quality=82, optimize=True)
            try:
                return self.analyze_media(str(temp_path), question or 'حلل ما يظهر على الشاشة واشرح العناصر المهمة.', api_key)
            finally:
                temp_path.unlink(missing_ok=True)
        except ImportError as exc:
            return f'تحليل الشاشة يحتاج mss وPillow: {exc}'
        except Exception as exc:
            return f'تعذر التقاط الشاشة أو تحليلها: {exc}'

    def image_ocr(self, path: str) -> str:
        """Extract Arabic/English text locally from images and scanned PDFs."""
        raw = str(path or '').strip().strip('"')
        if not raw:
            return 'حدد مسار صورة أو ملف PDF أولًا.'
        p = Path(raw).expanduser().resolve()
        if not p.is_file():
            return 'الملف غير موجود.'
        if p.stat().st_size > 30 * 1024 * 1024:
            return 'حجم الملف أكبر من الحد الآمن (30 ميجابايت).'
        if p.suffix.lower() not in {'.pdf', '.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff', '.webp'}:
            return 'صيغة الملف غير مدعومة. الصيغ المدعومة: PDF وPNG وJPG وBMP وTIFF وWEBP.'
        try:
            from lok_capabilities import DocumentReader
            extracted = DocumentReader.read(p, ocr_enabled=True)
            if extracted.startswith('لم أتمكن من استخراج نص من PDF'):
                return extracted
            if p.suffix.lower() == '.pdf':
                return 'النص المستخرج محليًا من PDF عبر OCR (عربي + إنجليزي):\n' + extracted[:120000]
            return 'النص المقروء محليًا من الصورة (عربي + إنجليزي):\n' + extracted[:120000]
        except ImportError as exc:
            missing = getattr(exc, 'name', None) or str(exc)
            return f'ميزة OCR تحتاج تثبيت المكوّن الناقص ({missing}). راجع requirements-optional.txt.'
        except FileNotFoundError as exc:
            return f'تعذر تشغيل Tesseract OCR: {exc}'
        except Exception as exc:
            return f'تعذر استخراج النص عبر OCR: {type(exc).__name__}: {exc}'

    def mouse_keyboard_action(self, action: str, value: str = '') -> str:
        """Perform a narrowly scoped, explicitly requested desktop input action."""
        if not self.state.setdefault('permission_gates', {}).get('mouse_keyboard', False):
            return 'التحكم بالماوس والكيبورد ممنوع افتراضيًا. اسمح به باستخدام: الصلاحية ماوس وكيبورد سماح.'
        if os.name != 'nt':
            return 'التحكم بالماوس والكيبورد متاح على Windows فقط.'
        try:
            import pyautogui
        except ImportError:
            return 'التحكم بالماوس والكيبورد يحتاج تثبيت pyautogui.'
        try:
            pyautogui.FAILSAFE = True
            pyautogui.PAUSE = 0.12
            if action in {'click', 'move'}:
                match = re.fullmatch(r'\s*(\d{1,5})\s*[,، ]\s*(\d{1,5})\s*', value)
                if not match:
                    return 'اكتب إحداثيين صحيحين، مثال: انقر عند 500 300.'
                x, y = map(int, match.groups())
                width, height = pyautogui.size()
                if not (0 <= x < width and 0 <= y < height):
                    return f'الإحداثيات خارج مساحة الشاشة ({width}×{height}).'
                if action == 'click':
                    pyautogui.click(x=x, y=y)
                    return f'تم النقر مرة واحدة عند ({x}, {y}).'
                pyautogui.moveTo(x, y, duration=0.2)
                return f'تم تحريك المؤشر إلى ({x}, {y}).'
            if action == 'type':
                if not value or len(value) > 1000:
                    return 'النص فارغ أو أطول من 1000 حرف.'
                pyautogui.write(value, interval=0.015)
                return 'تم إرسال النص إلى موضع الكتابة النشط.'
            if action == 'press':
                key = value.strip().lower()
                allowed_keys = {'enter', 'esc', 'tab', 'space', 'backspace', 'delete',
                                'up', 'down', 'left', 'right', 'home', 'end', 'pageup', 'pagedown'}
                if key not in allowed_keys:
                    return 'المفاتيح المفردة المسموحة: Enter وEsc وTab وSpace وBackspace وDelete والأسهم وHome وEnd وPageUp وPageDown.'
                pyautogui.press(key)
                return f'تم الضغط على المفتاح {key}.'
            return 'الإجراءات المتاحة: click وmove وtype وpress.'
        except Exception as exc:
            return f'تعذر تنفيذ إدخال الماوس/الكيبورد: {type(exc).__name__}: {exc}'

    def window_action(self, action: str, title_fragment: str) -> str:
        if not self.state.setdefault('permission_gates', {}).get('window_automation', False):
            return 'أتمتة النوافذ ممنوعة افتراضيًا. اسمح بها باستخدام: الصلاحية أتمتة النوافذ سماح.'
        if os.name != 'nt': return 'التحكم في النوافذ مدعوم على Windows فقط.'
        if action not in {'minimize', 'restore', 'focus', 'close'}: return 'الأوامر المتاحة: تصغير، استعادة، تركيز، إغلاق.'
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            matches = []
            callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            user32.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
            user32.EnumWindows.restype = wintypes.BOOL
            def callback(hwnd, _):
                if user32.IsWindowVisible(hwnd):
                    n = user32.GetWindowTextLengthW(hwnd)
                    if n:
                        buf = ctypes.create_unicode_buffer(n + 1); user32.GetWindowTextW(hwnd, buf, n + 1)
                        if title_fragment.casefold() in buf.value.casefold(): matches.append((hwnd, buf.value))
                return True
            user32.EnumWindows(callback_type(callback), 0)
            if not matches: return f'لم أجد نافذة تحتوي على: {title_fragment}'
            hwnd, title = matches[0]
            if action == 'minimize': user32.ShowWindow(hwnd, 6)
            elif action == 'restore': user32.ShowWindow(hwnd, 9)
            elif action == 'close':
                # WM_CLOSE (0x0010) is the graceful close: the app can still
                # prompt to save unsaved work. Never use DestroyWindow here.
                user32.PostMessageW(hwnd, 0x0010, 0, 0)
                return f'تم إرسال طلب إغلاق النافذة: {title}'
            else:
                user32.ShowWindow(hwnd, 9); user32.SetForegroundWindow(hwnd)
            return f"تم تنفيذ {'تصغير' if action == 'minimize' else 'استعادة' if action == 'restore' else 'تركيز'} النافذة: {title}"
        except Exception as exc:
            return f'تعذر التحكم في النافذة: {exc}'



    def readiness_report(self, api_key: str | None = None) -> str:
        import importlib.util
        def has_module(name: str) -> bool:
            # Test doubles and embedded applications may provide a loaded module
            # without a ModuleSpec; find_spec raises ValueError in that case.
            if name in sys.modules:
                return True
            try:
                return importlib.util.find_spec(name) is not None
            except (ImportError, ValueError, AttributeError):
                return False

        tesseract_path = shutil.which('tesseract')
        if not tesseract_path and os.name == 'nt':
            candidates = [Path(os.environ.get('ProgramFiles', r'C:\Program Files')) / 'Tesseract-OCR' / 'tesseract.exe',
                          Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Tesseract-OCR' / 'tesseract.exe']
            tesseract_path = next((str(path) for path in candidates if path.is_file()), None)
        tesseract_languages = False
        if tesseract_path:
            try:
                language_result = subprocess.run([tesseract_path, '--list-langs'], capture_output=True, text=True, timeout=8, shell=False)
                language_text = (language_result.stdout or '') + (language_result.stderr or '')
                tesseract_languages = language_result.returncode == 0 and all(code in language_text.split() for code in ('ara', 'eng'))
            except Exception:
                tesseract_languages = False
        checks = {
            'Groq SDK': has_module('groq'),
            'Pillow': has_module('PIL'),
            'mss': has_module('mss'),
            'pytesseract': has_module('pytesseract'),
            'Tesseract executable': bool(tesseract_path),
            'Tesseract Arabic + English data': tesseract_languages,
            'psutil': has_module('psutil'),
            'pyautogui': has_module('pyautogui'),
            'edge-tts': has_module('edge_tts'),
            'PySide6': has_module('PySide6'),
            'Ruff': shutil.which('ruff') is not None,
            'VS Code CLI': shutil.which('code') is not None,
            'FFmpeg': shutil.which('ffmpeg') is not None,
            'FFprobe': shutil.which('ffprobe') is not None,
            'GROQ_API_KEY': bool(api_key),
            'LibreOffice (soffice)': shutil.which('soffice') is not None or shutil.which('libreoffice') is not None,
            'OpenCV (camera)': has_module('cv2'),
            'sounddevice (microphone)': has_module('sounddevice'),
            'faster-whisper (speech transcription)': has_module('faster_whisper'),
            'Vosk (offline speech)': has_module('vosk'),
            'Porcupine wake-word SDK': has_module('pvporcupine'),
        }
        lines = ['فحص جاهزية LOKY — المتطلبات الخارجية:']
        lines.extend(f"{'✓' if ok else '✗'} {name}: {'متاح' if ok else 'غير متاح'}" for name, ok in checks.items())
        lines.append('')
        if not checks['GROQ_API_KEY']:
            lines.append('يلزم مفتاح GROQ_API_KEY في .env للتحقق من الادعاءات والتحليل البصري والتحليل المتقدم.')
        if not checks['Tesseract executable'] or not checks['Tesseract Arabic + English data']:
            lines.append('يلزم تثبيت Tesseract OCR مع ملفات اللغة ara وeng لقراءة الشاشة والصور وPDF الممسوح.')
        if not checks['FFmpeg'] or not checks['FFprobe']:
            lines.append('يلزم FFmpeg وFFprobe لتحليل الفيديو واستخراج الإطارات.')
        if not checks['VS Code CLI']:
            lines.append('يلزم تثبيت VS Code وإضافة أمر code إلى PATH لفتح المشروعات مباشرة.')
        if not checks['pyautogui']:
            lines.append('يلزم pyautogui للتحكم في مفاتيح الوسائط وبعض إجراءات الإدخال.')
        if not checks['LibreOffice (soffice)']:
            lines.append('يلزم LibreOffice لتحويل المستندات إلى PDF محليًا.')
        if not checks['OpenCV (camera)']:
            lines.append('يلزم OpenCV (opencv-python) لمسار التقاط الكاميرا والتعرف البصري.')
        if not checks['sounddevice (microphone)']:
            lines.append('يلزم sounddevice للوصول إلى الميكروفون؛ يجب السماح به من إعدادات Windows.')
        if not checks['faster-whisper (speech transcription)']:
            lines.append('يلزم faster-whisper مع نموذج صوت مناسب لتفريغ الكلام محليًا.')
        if not checks['Vosk (offline speech)']:
            lines.append('Vosk خيار إضافي للتعرف على الكلام دون اتصال بعد تنزيل نموذج اللغة.')
        if not checks['Porcupine wake-word SDK']:
            lines.append('كلمة التنشيط المستمرة تحتاج محرك wake-word مثل Porcupine وإعداد مفتاحه/نموذجه.')
        lines.append('ملاحظة: فحص المتطلبات لا يثبت أن كل جهاز/حساب خارجي يعمل؛ يلزم اختبار التكامل عند توفره.')
        return '\n'.join(lines)

    def commands_help(self) -> str:
        return """أوامر ميزات LOKY المطوّرة:
• فحص جاهزية الميزات
• راقب التنزيلات (متابعة الملفات الجديدة والتنزيلات غير المكتملة وفحص ثابت لملفات التثبيت)

الأمان والخصوصية
• الخصوصية خاص / متوازن / عادي
• اشرح الإجراء [وصف الإجراء]
• اعرض الصلاحيات التفصيلية
• الصلاحية إنشاء ملفات سماح
• الصلاحية تعديل ملفات سماح
• الصلاحية أتمتة النوافذ سماح
• الصلاحية تشغيل سير العمل سماح
• الصلاحية ماوس وكيبورد سماح
• الصلاحية تحكم كامل بالجهاز سماح   (يفعّل: نفّذ على الجهاز ...)
• الصلاحية رؤية الشاشة سماح   (يفعّل: اشرح الشاشة)
• الصلاحية استخدام الكاميرا سماح

المعرفة والتحليل
• تحقق من ادعاء [الادعاء] (بحث ويب عبر Groq)
• تحقق من المصدر https://example.com (فحص اتصال)
• افهرس مجلد [المسار] ثم ابحث في المعرفة [كلمات]
• راجع القرار [الموضوع]
• حاكي القرار [القرار والبدائل والقيود]

المهام والجهاز
• إحاطة الجهاز / إحاطة
• اقترح الخطوة التالية
• ابدأ مهمة خلفية بصمة [مسار ملف]
• حالة المهام الخلفية
• اعرض النوافذ
• انقر عند 500 300 / حرك الماوس إلى 500 300
• اكتب على الكيبورد [النص] / اضغط مفتاح enter
• صغر نافذة [جزء من عنوانها]
• استعد نافذة [جزء من عنوانها]
• ركز على نافذة [جزء من عنوانها]
• اقفل نافذة [جزء من عنوانها] (إغلاق رشيق مع فرصة الحفظ)
• سجل جلسات التحكم / راجع آخر جلسة تحكم / أعد تشغيل آخر جلسة
• شخّص آخر فشل تحكم / وضع المراقب الهادئ
• احفظ آخر جلسة كأتمتة [الاسم] • الأتمتات • شغّل أتمتة [الاسم] • احذف أتمتة [الاسم]
• اقرأ الشاشة / حلل الشاشة بصريًا
• حلل بالكاميرا | [السؤال] (لقطة واحدة عند الطلب)
• بودكاست دراسي (تحويل المادة إلى حوار صوتي بصوتين)
• صوت مذيع البودكاست بودي|سلمى • صوت خبير البودكاست بودي|سلمى
• أرفق ملفًا صوتيًا ثم: قص الصوت من 5 إلى 30 • ارفع الصوت بنسبة 50% • خفّف الصوت • سرّع الصوت 1.5x • بطّئ الصوت
• طبّع الصوت (تطبيع الجهارة) • ادمج أصوات (ملفان WAV على الأقل) • ترجمات SRT تُصدَّر تلقائيًا مع ملخص المحاضرة
• افحص الميكروفون
• احفظ الصوت الحالي باسم [الاسم] • بدّل الصوت إلى [الاسم] • الأصوات المحفوظة

التطوير والملفات
• راجع المشروع ساكنًا [مسار المشروع]
• اختبر المشروع في نسخة مؤقتة [مسار المشروع]
• افحص ملف بايثون [مسار الملف]
• افحص الملف [مسار الملف]
• أنشئ ملف [الاسم] | [المحتوى]
• جهز تعديل ملف [المسار] | [النص القديم] | [النص الجديد] ثم اعتمد التعديل [المعرّف]

الوسائط والتخصيص
• احسب [عملية رياضية]
• شغل مؤقت 5 دقائق / حالة المؤقت / الغ المؤقت
• شغل أو وقف الموسيقى / التالي / السابق
• غيّر الثيم فروست / أزرق / فاتح
• أنشئ خطة تعلم [هدف] ثم أكملت خطة 1 خطوة [اسم الخطوة]
• شخصية LUNA متوازن / تقني / محلل / رفيق / باحث / مختصر
• اختر صوت بودي / اختر صوت سلمى
• سرعة الصوت بطيء / طبيعي / سريع
• حلل محتوى الصورة [المسار] | [سؤالك]
• حلل الفيديو [المسار] | [سؤالك]
• إحصائيات الاستخدام

ملاحظة: بعض الوظائف تتطلب GROQ_API_KEY أو Tesseract OCR أو FFmpeg أو تفعيل صلاحية محددة. التحليل السحابي لا يعمل في وضع الخصوصية الخاص."""

    def handle(self, message: str, tasks: list[dict] | None = None, api_key: str | None = None) -> str | None:
        s=message.strip(); low=s.lower()
        # Natural Arabic variants for local, read-only device status requests.
        normalized = re.sub(r'[؟?!،,.؛:ـ\s]+', ' ', s).strip().casefold()
        health_phrases = {
            'ايه اخبار الجهاز', 'إيه أخبار الجهاز', 'اخبار الجهاز', 'أخبار الجهاز',
            'الجهاز عامل ايه', 'الجهاز عامل إيه', 'حالة الجهاز', 'صحة الجهاز',
            'احوال الجهاز', 'أحوال الجهاز', 'معلومات الجهاز', 'مواصفات الجهاز',
            'اداء الجهاز', 'أداء الجهاز', 'كيف حالة الجهاز', 'كيف الجهاز'
        }
        if normalized in {re.sub(r'\s+', ' ', x).strip().casefold() for x in health_phrases}:
            return self.health()
        if s in ('اعرض أوامر الميزات','اعرض اوامر الميزات','مساعدة الميزات'):return self.commands_help()
        if s in ('فحص جاهزية الميزات','افحص جاهزية لوكي','متطلبات الميزات'):return self.readiness_report(api_key)
        if s in ('راقب التنزيلات','افحص التنزيلات','فحص التنزيلات'):return self.monitor_downloads()
        m=re.match(r'^(?:وضع الخصوصية|الخصوصية)\s*(?:[:：]?\s*(عادي|متوازن|خاص))?$',s)
        if m:return self.privacy(m.group(1))
        if s in ('اشرح الإجراء','اشرح الاجراء','ليه هتعمل كده'):return self.explain('')
        m=re.match(r'^(?:سجل مصدر|احفظ مصدر)\s+(https?://\S+)(?:\s*[|｜]\s*(.*))?$',s,re.I)
        if m:return self.log_source(m.group(1),m.group(2) or '')
        if s in ('اعرض المصادر','سجل المصادر'):return self.sources_report()
        if s in ('إحاطة الجهاز','احاطة الجهاز','صحة الجهاز','حالة الجهاز'):return self.health()
        if s in ('اعرض النوافذ','النوافذ المفتوحة','إدارة النوافذ'):return self.windows()
        m=re.match(r'^(?:فحص تجريبي|اختبر بأمان)\s+(.+)$',s)
        if m:return self.sandbox_check(m.group(1))
        m=re.match(r'^(?:راجع المشروع ساكنًا|راجع المشروع ساكنا|افحص المشروع بأمان)\s+(.+)$',s)
        if m:return self.audit_project(m.group(1))
        m=re.match(r'^(?:اختبر المشروع في نسخة مؤقتة|شغل اختبارات المشروع)\s+(.+)$',s)
        if m:return self.run_project_tests(m.group(1))
        m=re.match(r'^(?:أنشئ|انشئ)\s+خطة تعلم\s+(.+)$',s)
        if m:return self.learning_path(m.group(1))
        if s in ('خطط التعلم','اعرض خطط التعلم','تقدم التعلم'):return self.learning_path('')
        m=re.match(r'^أكملت خطة\s+(\d+)\s+خطوة\s+(.+)$',s)
        if m:return self.learning_progress(int(m.group(1)),m.group(2),True)
        m=re.match(r'^أعد خطة\s+(\d+)\s+خطوة\s+(.+)$',s)
        if m:return self.learning_progress(int(m.group(1)),m.group(2),False)
        if s in ('إحاطة','احاطة','ملخص مهامي','تقرير الحالة'):return self.mission(tasks)
        if s in ('احصائيات الاستخدام','إحصائيات الاستخدام','تحليل الاستخدام'):return self.analytics()
        m=re.match(r'^(?:حلل من زوايا متعددة|راجع القرار)\s+(.+)$',s)
        if m:return self.multi_view(m.group(1),api_key)
        m=re.match(r'^(?:حاكي القرار|قارن السيناريوهات)\s+(.+)$',s)
        if m:return self.simulate(m.group(1),api_key)
        m=re.match(r'^(?:اقتراح حسب السياق|اقتراح سياقي)\s*[:：]?\s*(.*)$',s)
        if m:return self.proactive_hint(m.group(1)) or 'لا يوجد اقتراح سياقي واضح حاليًا.'
        if s in ('اقترح الخطوة التالية','ماذا أفعل الآن','ايه الخطوة الجاية'):return self.next_action(tasks)
        if s in ('حالة المهام الخلفية','اعرض المهام الخلفية'):return self.background_jobs_report()
        m=re.match(r'^(?:ابدأ مهمة خلفية جرد|شغل جرد بالخلفية)\s+(.+)$',s)
        if m:return self.start_background_job('list',m.group(1))
        m=re.match(r'^(?:ابدأ مهمة خلفية بصمة|احسب بصمة بالخلفية)\s+(.+)$',s)
        if m:return self.start_background_job('hash',m.group(1))
        m=re.match(r'^(?:جرد مجلد|احص مجلد)\s+(.+)$',s)
        if m:return self.background_job('list',m.group(1))
        m=re.match(r'^(?:احسب بصمة|هاش الملف)\s+(.+)$',s)
        if m:return self.background_job('hash',m.group(1))
        m=re.match(r'^(?:حلل بالكاميرا|افحص بالكاميرا)(?:\s*[|｜]\s*(.*))?$',s,re.S)
        if m:return self.camera_capture_analysis(m.group(1) or '',api_key)
        m=re.match(r'^(?:حلل محتوى الصورة|حلل الفيديو|حلل الوسائط)\s+([^|｜]+)(?:[|｜](.*))?$',s,re.S)
        if m:return self.analyze_media(m.group(1),m.group(2) or 'صف ما يظهر واذكر التفاصيل المهمة.',api_key)
        m=re.match(r'^(?:حلل صورة او فيديو|معلومات الصورة|معلومات الفيديو)\s+(.+)$',s)
        if m:return self.image_video_info(m.group(1))
        m=re.match(r'^(?:تحقق من ادعاء|تحقق من الادعاء)\s+(.+)$',s)
        if m:return self.verify_claim(m.group(1),api_key)
        m=re.match(r'^(?:تحقق من المصدر|افحص الرابط)\s+(https?://\S+)$',s,re.I)
        if m:return self.verify_source(m.group(1))
        m=re.match(r'^(?:افهرس مجلد|فهرس مجلد المعرفة)\s+(.+)$',s)
        if m:return self.index_knowledge(m.group(1))
        m=re.match(r'^(?:ابحث في المعرفة|ابحث في الملفات المفهرسة)\s+(.+)$',s)
        if m:return self.search_knowledge(m.group(1))
        if s in ('اعرض الصلاحيات التفصيلية','صلاحياتي'):return self.permission()
        m=re.match(r'^(?:الصلاحية)\s+(إنشاء ملفات|تعديل ملفات|تشغيل برامج|أتمتة النوافذ|تشغيل سير العمل|ماوس وكيبورد|تحكم كامل بالجهاز|رؤية الشاشة|استخدام الكاميرا|وصول الإنترنت)\s+(سماح|منع)$',s)
        if m:return self.permission(m.group(1),m.group(2))
        m=re.match(r'^(?:انقر عند|اضغط بالماوس عند)\s+(.+)$',s)
        if m:return self.mouse_keyboard_action('click',m.group(1))
        m=re.match(r'^(?:حرك الماوس إلى|حرك المؤشر إلى)\s+(.+)$',s)
        if m:return self.mouse_keyboard_action('move',m.group(1))
        m=re.match(r'^(?:اكتب على الكيبورد|اكتب نص)\s+(.+)$',s,re.S)
        if m:return self.mouse_keyboard_action('type',m.group(1))
        m=re.match(r'^(?:اضغط مفتاح|اضغط زر)\s+([a-zA-Z]+)$',s)
        if m:return self.mouse_keyboard_action('press',m.group(1))
        m=re.match(r'^اعتمد التعديل\s+([a-f0-9]{8})$',s,re.I)
        if m:return self.approve_file_edit(m.group(1))
        m=re.match(r'^جهز تعديل ملف\s+([^|｜]+)[|｜]([^|｜]*)[|｜](.*)$',s,re.S)
        if m:return self.prepare_file_edit(m.group(1),m.group(2),m.group(3))
        m=re.match(r'^(?:افحص ملف امنيا|افحص الملف)\s+(.+)$',s)
        if m:return self.file_scan(m.group(1))
        if s in ('افحص العمليات المشبوهة','راجع العمليات'):return self.process_report()
        if s in ('اقرأ الشاشة','اقرأ نص الشاشة'):return self.screen_ocr()
        m=re.match(r'^(?:حلل الشاشة بصريًا|حلل الشاشة بصريا)(?:\s*[|｜]\s*(.*))?$',s,re.S)
        if m:return self.analyze_screen(m.group(1) or '',api_key)
        m=re.match(r'^(?:اقرأ نص الصورة|استخرج النص من الصورة)\s+(.+)$',s)
        if m:return self.image_ocr(m.group(1))
        m=re.match(r'^(?:صغر نافذة|صغّر نافذة)\s+(.+)$',s)
        if m:return self.window_action('minimize',m.group(1))
        m=re.match(r'^(?:استعد نافذة|اظهر نافذة)\s+(.+)$',s)
        if m:return self.window_action('restore',m.group(1))
        m=re.match(r'^(?:ركز على نافذة|انتقل لنافذة)\s+(.+)$',s)
        if m:return self.window_action('focus',m.group(1))
        m=re.match(r'^(?:اقفل نافذة|أغلق نافذة|اغلق نافذة)\s+(.+)$',s)
        if m:return self.window_action('close',m.group(1))
        return None
