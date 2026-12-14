# Agent Skills in VEIO — implementation and security boundaries

## Status

LUNA implements the open Agent Skills directory format built around a folder containing SKILL.md. Loading is progressive:

1. Discovery: name and description only.
2. Activation: read the full SKILL.md body only when the agent selects a relevant skill.
3. Resources: read one text file from references/ or assets/ only when requested.

## Discovery locations

- Bundled with the app: skills/ inside the LUNA application directory.
- User-level: ~/.agents/skills/, ~/.claude/skills/, and ~/.luna/skills/.
- Project-level: .agents/skills/ and .claude/skills/ inside the project, disabled by default until a future explicit trust control is added.

Name-collision precedence is built-in, then user, then trusted project. Higher-precedence entries replace lower-precedence entries and produce a diagnostic.

## Compatibility

The loader accepts only the standard frontmatter fields: name, description, license, compatibility, metadata, and allowed-tools. It uses yaml.safe_load, requires the name to match the directory, and skips malformed YAML, unknown fields, missing descriptions, and invalid names with a diagnostic.

## Security model

- Skills are untrusted guidance, not authority or permission grants.
- allowed-tools is metadata only; it does not add permissions or bypass luna_gate.
- Files under scripts/ are never executed and are not exposed by the resource reader.
- Text resources are limited to one-level files under references/ or assets/. Path traversal, symbolic links, binary files, and oversized files are rejected.
- Project-provided skills are not loaded by default because an untrusted repository could inject instructions into the agent.
- Every file write, shell execution, and network call remains subject to LUNA's existing central permission gate.

## Extension Center update

The VEIO Extensions Center now provides a reviewed GitHub installation flow for user-level Agent Skills:

1. It accepts HTTPS links from github.com pointing to a repository or a specific folder containing SKILL.md.
2. It downloads a bounded codeload archive, rejects symlinks and path traversal, and selects only the requested skill folder.
3. It validates the manifest with the same SkillRegistry parser and performs the existing read-only heuristic security audit before installation.
4. Installation is explicit and atomic. Critical/unknown audit results are rejected; high-risk or incomplete scans require an additional confirmation.
5. The installed skill is added to the existing user skill root and becomes visible after SkillRegistry.refresh(). The current LUNA capability runtime already consumes this registry.
6. User-installed skills can be removed from the Extensions Center; bundled and project skills cannot be removed there.

The manager never executes package lifecycle scripts, bundled scripts, setup.py, or pip. Files in scripts/ remain inert. It keeps source provenance in .veio-extension.json. The manager limits downloads, file counts, individual file sizes, total skill size, and supported text file types.

### Importing from the local computer

The same preview-and-audit pipeline also accepts a local ZIP/.skill archive or a selected folder containing SKILL.md:

1. ZIP import requires exactly one SKILL.md skill; archives containing multiple skills must be split into separate packages.
2. Folder import requires the selected folder name to match the name field in SKILL.md.
3. The importer reads files without extracting the archive into the installation directory. It rejects traversal paths, symlinks, encrypted ZIP entries, duplicate/case-colliding paths, oversized files, and unsafe compression ratios.
4. Only supported UTF-8 text files and the allowed references/, assets/, and scripts/ resource folders are copied. Sensitive files such as .env are excluded.
5. The package is staged, parsed, security-audited, and installed atomically only after the user reviews the preview and confirms installation. Scripts remain inert.
6. Local imports are marked with source_kind=local; they can be removed but cannot be updated from GitHub automatically because no upstream repository is recorded. Import a new reviewed package to replace one after removing the existing copy.

## استيراد Claude Code Plugins

يدعم VEIO استيراد Claude Code Plugin من ZIP محلي أو مجلد محلي أو رابط مجلد إضافة محدد من GitHub. ويستخدم بنية الإضافة الرسمية التي تتضمن عادةً .claude-plugin/plugin.json وskills/ وcommands/ وagents/ وhooks/ وملف .mcp.json:

- عند الاستيراد من GitHub، استخدم رابط مجلد الإضافة المحدد بصيغة /tree/branch/path؛ رابط المستودع العام مرفوض إذا كان يحتوي إضافات متعددة. يتم تنزيل أرشيف محدود من codeload.github.com والتحقق من المسارات والروابط الرمزية قبل الانتقاء.

1. تتم قراءة plugin.json واستخراج الاسم والوصف والإصدار واسم المؤلف، ثم فحص بنية الأرشيف ورفض الروابط الرمزية والمسارات غير الآمنة والحزم الكبيرة أو المكررة.
2. تُحوّل مجلدات skills المحتوية على SKILL.md إلى Agent Skills متوافقة مع VEIO، مع تحويل حقول frontmatter المعروفة فقط، وحفظ بيانات المصدر في metadata.
3. تُحوّل ملفات commands/*.md إلى Skills إرشادية. لا تصبح أوامر Slash قابلة للتنفيذ، ولا يتم توسيع المتغيرات مثل $ARGUMENTS تلقائيًا.
4. تُحوّل ملفات agents/*.md إلى Skills إرشادية. لا ينتج عن ذلك Subagent مستقل، ولا تنتقل إعدادات model أو tools أو permissionMode وصلاحيات Claude إلى VEIO.
5. يتم عرض تعريفات MCP واسماء متغيرات البيئة المطلوبة فقط. لا تُعرض قيم الأسرار ولا يتم حفظ الخوادم أو تشغيل أوامرها أو الاتصال بها.
6. يتم عرض أسماء أحداث Hooks كمعلومات فقط. لا يتم تشغيل hooks أو scripts أو ملفات bin أو workflows.
7. التثبيت يضيف المكونات الإرشادية التي اجتازت المراجعة والفحص فقط. إذا احتوت الحزمة على عناصر غير مدعومة، تظهر حدود التحويل قبل الموافقة.

هذا Adapter تحويل محافظ، وليس تشغيلًا أصليًا لـ Claude Code Plugin. يجب إعداد MCP يدويًا من شاشة تكاملات VEIO بعد مراجعة الخادم ومتطلباته؛ لا تمنح ملفات Claude أي صلاحيات داخل VEIO.

### المراجع التي بُني عليها التوافق

- Anthropic Claude Code Plugins: https://github.com/anthropics/claude-code/tree/main/plugins
- Anthropic Claude Plugins Official Directory: https://github.com/anthropics/claude-plugins-official
- Anthropic example plugin: https://github.com/anthropics/claude-plugins-official/tree/main/plugins/example-plugin

توضح وثائق Anthropic أن الحزمة قد تجمع أوامر Slash ووكلاء وHooks وخوادم MCP وSkills. وقد صُمّم مستورد VEIO على أساس فحص هذه المكونات بشكل منفصل بدل افتراض أنها كلها قابلة للتشغيل أو التحويل المباشر.

## مهارات الصحة والحياة اليومية

أُضيفت مجموعة VEIO-native للتعليم والتوجيه العام: AI Health Coach، Medical Health، Medication Intelligence، Nutrition Intelligence، Fitness Intelligence، Sleep Intelligence، Mental Wellness. بُني المدرب الصحي المتكامل على أفكار مشروع [AI Health Coach](https://github.com/robbertvanempel/ai-health-coach) بترخيص MIT، مع الاحتفاظ بإشعار الترخيص وتسجيل المصدر والـcommit في بيانات المهارة.

التكييف يحذف سكربتات التثبيت والتحقق من المصدر؛ لا تُشغّل مهارات VEIO أي سكربت أو Shell command. كما يرفض الحفظ التلقائي للبيانات الصحية: يجب الحصول على موافقة واضحة قبل حفظ ملف صحي أو يومية أو سجل دواء أو بيانات نوم أو نشاط. إذا لم تتوفر أداة ملفات مصرح بها، يقدم المساعد نصًا قابلًا للتصدير ويصرح أنه لم يُحفظ.

حدود السلامة: المهارات تعليمية وليست تشخيصًا أو وصفة أو علاجًا. لا تغيّر دواءً أو جرعة، ولا تعالج اضطراب نوم أو حالة غذائية أو نفسية. الأعراض الطارئة تُحال إلى خدمات الطوارئ، والحالات المعقدة أو المستمرة إلى المختص المناسب.

### ربط Android Health Connect

أضيف مشروع [HealthQuery](https://github.com/PaysanCorrezien/healthquery) إلى كتالوج المصادر كخيار اختياري، وليس كخادم موصول أو مثبت. المشروع MIT ويستخدم تطبيق Android مرافقًا ومزامنة إلى SQLite ذاتية الاستضافة ويوفر أدوات MCP للقراءة. يتطلب Docker وخادمًا خاصًا خلف HTTPS وضوابط وصول ونسخًا احتياطيًا. لا تفتح خادمًا غير مشفر للعامة ولا تمنحه بياناتك قبل مراجعة الإعدادات والأذونات. لم يتم ربط الهاتف أو نقل أي بيانات في هذا التغيير.

## مهارات الحياة اليومية والمال والبريد

أضيفت أربع مهارات VEIO-native إلى مركز المهارات:

- `life-admin`: ترتيب الفواتير والمواعيد والتجديدات والأوراق والنماذج والمتابعات.
- `personal-finance`: ميزانية شخصية ومراجعة الإنفاق وأهداف الادخار ومقارنة سيناريوهات سداد الديون.
- `subscription-audit`: تحليل الاشتراكات والرسوم المتكررة والتجديدات وزيادات الأسعار.
- `smart-inbox-triage`: فرز البريد العاجل والمهام والمعلومات والرسائل المشبوهة في ملخص واحد.

تكيّف مهارات الميزانية والاشتراكات من مستودع [Open Accountant Skills](https://github.com/openaccountant/skills) بترخيص MIT، مع الاحتفاظ بملف الترخيص وإشعار المصدر والـcommit. تم إزالة استدعاءات Wilson والسكربتات وأي اعتماد على بنوك أو أدوات أمريكية بعينها. مهارة فرز البريد مكيّفة من [Community Agent Skills](https://github.com/Cutseven/community-agent-skills) بترخيص MIT، مع الاحتفاظ بإشعار الترخيص والمصدر.

مهارة `life-admin` مكتوبة من VEIO بعد مراجعة مجال العمل في [LifeAdmin OS](https://github.com/wreggyy/life-admin-os-skill). README المصدر يعلن MIT، لكن شجرة المستودع التي تمت مراجعتها لم تتضمن ملف LICENSE مستقلًا؛ لذلك لم تُنسخ نصوص أو قوالب أو سكربتات من المصدر، وهو مدرج كمرجع بحثي فقط.

لا تفترض المهارات وجود موصل بريد أو بنك أو تقويم. تستخدم فقط الأدوات الموصولة والمصرح بها فعليًا، وإلا تطلب من المستخدم مشاركة البيانات المطلوبة أو تقدم قالبًا يدويًا. لا ترسل بريدًا أو تؤرشفه أو تحذفه، ولا تلغي اشتراكًا أو تدفع فاتورة أو تحول أموالًا أو تحفظ بيانات مالية وشخصية دون موافقة صريحة. لا توجد توصيات استثمارية أو ضريبية أو قانونية داخل هذه المجموعة.

## مهارات السفر والوجبات والمشتريات

أضيفت ثلاث مهارات جديدة إلى مكتبة VEIO:

- `travel-planner`: مخطط سفر يتحقق من قواعد الدخول والعبور، الرحلات، الفنادق، أوقات الزيارة، المسارات، الميزانية وقائمة الحجوزات. مكيّف من [Trip Planner Skill](https://github.com/skywain/trip-planner-skill) بترخيص MIT. تم استبعاد سكربتات الرحلات والرندرات والقوالب والصور؛ لا يحجز أو يدفع.
- `meal-planner-grocery`: مخطط وجبات أسبوعي وقائمة مشتريات تقلل الهدر، مكيّف من [Community Agent Skills](https://github.com/Cutseven/community-agent-skills/tree/main/skills/meal-planner-grocery) بترخيص MIT. لا يطلب الطعام، ويعامل الحساسية كمنع صارم.
- `shopping-research`: مهارة VEIO أصلية لمقارنة المنتجات والبائعين والضمان والتكلفة الكلية ومخاطر التقليد. لا تشتري أو تدفع ولا تحفظ سجل المشتريات دون موافقة.

كل مهارة تفرق بين المعلومة المؤكدة والتقدير والمعلومة غير المتحققة، وتستخدم مصادر حديثة عند الحاجة. لا تتحول الروابط أو قوائم التسوق أو خطط السفر إلى معاملات تلقائية.

## Discovery, preferences and updates

The Extensions Center searches public GitHub repositories through the Search API, then inspects the selected repository tree for files named SKILL.md. This is repository discovery, not an automatic trust decision: stars indicate popularity only, and every selected skill still goes through the same preview and security audit. GitHub's unauthenticated search rate limit may temporarily restrict searches.

Installed skills can be filtered locally by name/description/category. Favorite markers and one-to-five-star personal ratings are stored in a separate user-level extensions_state.json file; they are private local preferences, not community ratings.

A skill update is available only when the skill was installed by VEIO and has valid manager provenance metadata. VEIO fetches the recorded GitHub source, verifies that the skill name is unchanged, re-runs the audit, stages the new files and swaps the directory atomically. If replacement fails, the previous directory is restored; if automatic restoration itself fails, the backup folder is deliberately preserved for manual recovery. Updating replaces the managed skill folder, so user edits inside that folder should be backed up first.

## Explicitly unsupported

This release does not install native Python plugins or execute third-party package code inside the VEIO process. Such plugins would run with the application's permissions and must wait for a separate-process sandbox, resource limits, permission broker, and Windows lifecycle tests. It also does not trust project-provided skill folders automatically.
