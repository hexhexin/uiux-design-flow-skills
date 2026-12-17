# ui-ux-design-flow 项目配置模板

复制到 **你的项目根目录** 下的 `.claude/ui-ux-design-flow.config.md`，或者直接开始做设计稿——
skill 第 0 步发现配置不存在，会拿下面的问题问你并自动生成。

**只有 A 组 4 项必须回答**，B 组全部可以留空走默认值，D 组由 skill 从代码里扫出来交你确认。留空不影响开工，
skill 真正用到某项时会单独问你，绝不自己瞎猜。

---

## A. 必答 4 项

没有这几项，第四步没法核对代码，没有旧稿的页面也没有现状可抄——设计稿只能照需求文档的文字瞎编，
而这正是本工作流要杜绝的头号问题。

- **代码本地路径**：`{{CODE_LOCAL_PATH}}`
  <!-- 例：~/work/your-app。skill 会直接读这里的文件。必须是已经 clone 到本机的目录。 -->

- **页面代码目录**：`{{PAGE_DIR}}`
  <!-- 例：lib/features/<模块>/presentation/，组件在其 widgets/ 下。
       相对上面那个路径填。不确定就先随便给个大致目录，skill 会自己往下找。 -->

- **文案来源**：`{{COPY_SOURCE}}`
  <!-- 例：lib/l10n/app_localizations_en.dart，或 src/locales/zh.json。
       设计稿里的每一句文案都从这里取，不许自己编。 -->

- **配色/主题来源**：`{{THEME_SOURCE}}`
  <!-- 例：lib/core/theme/colors.dart，或 tailwind.config.js。 -->

---

## B. 选填 13 项（留空即用默认值）

- **页面基准索引**：`{{PAGE_BASELINE}}`
  <!-- 默认：<设计稿输出目录>/页面基准索引.md。记录每个页面现在以哪份定稿的哪一屏为准，画稿时从那里拷现状，不读代码。
       有过往整合稿但没有索引时，skill 第 0 步会自动建；一份过往稿都没有就先不建。 -->

- **审阅节奏**：`{{REVIEW_PACE}}`
  <!-- 默认：逐步（每一步停一次）。填「合并」则只停两次：页面清单、审完改完的核对稿。 -->

- **项目/App 名称**：`{{PROJECT_NAME}}`
  <!-- 默认：取项目文件夹名。只影响设计稿标题和文件命名。 -->

- **技术栈**：`{{STACK}}`
  <!-- 默认：从代码里自动判断（有 pubspec.yaml 就是 Flutter，package.json 里有 react-native 就是 RN……）。
       影响调 ui-ux-pro-max 时传哪个 --stack。 -->

- **产品形态**：`{{PLATFORM}}`
  <!-- 默认：iOS + Android 双端 App。决定画多宽的手机框、要不要考虑响应式。 -->

- **代码仓库地址**：`{{CODE_REPO}}`
  <!-- 默认：从本地路径的 git remote 自动读。只在需要给别人贴链接时用得上。 -->

- **分支约定**：`{{BRANCHES}}`
  <!-- 默认：main = 线上生产，其余分支视为开发中。
       只有在需要区分「线上现状 vs 即将上线」时才重要。 -->

- **需求文档位置**：`{{PRD_LOCATION}}`
  <!-- 默认：开工时直接问你要，或让你把文档贴进对话。第一步靠它推导页面清单。 -->

- **设计稿输出目录**：`{{MOCKUP_DIR}}`
  <!-- 默认：docs/design/。整合稿和拆分后的单页都放这儿。 -->

- **决策日志路径**：`{{DECISION_LOG}}`
  <!-- 默认：<设计稿输出目录>/.decision-log.md。
       需求文档与代码矛盾、skill 建议与现有设计冲突，都记这里交你裁定。 -->

- **截图 skill 名**：`{{SHOTS_SKILL}}`
  <!-- 默认：ui-mockup-shots（本仓库自带）。第四步靠它逐屏出 PNG 肉眼核验。 -->

- **手机框 CSS class**：`{{SHELL_CLASS}}`
  <!-- 默认：.phone-shell（真实页面）/ .spec-shell（规格图）。改了要同步改 shots.py。 -->

- **公共组件目录**：`{{SHARED_WIDGETS}}`
  <!-- 默认：自己在代码里找 shared/ common/ components/ widgets/ 一类目录。
       确认弹窗、抽屉、toast 等通用组件在这里；画稿前先查，照搬不重画。
       有组件规格文档（如 DESIGN.md 的 Components 节）也一并写上。 -->

---

## D. Design token（第 0 步自动生成，你确认即可）

稿子里的字号、行高、间距优先取这里的值；不在表里的值必须能在代码里找到出处（写进 `frame-cap`）。
交稿前跑 `token_audit.py` 核对，它读的是本节最后那一行 tokens 注释。

**你不用手写。** 第 0 步会自己去 `{{THEME_SOURCE}}` 和代码里扫一遍，按下面的格式填好交你确认。
代码改了 token（加字号、改间距）时，记得同步改这一节和最后那一行。

- **来源**：`{{TOKEN_SOURCE}}`
  <!-- 例：lib/core/theme/（typography.dart、spacing.dart），或 tailwind.config.js 的 theme.extend。
       写上核对日期和分支，例：2026-01-05 核对 origin/main。 -->

- **字体**：`{{FONTS}}`
  <!-- 例：Inter 400 / 500 / 600 / 700（assets/fonts/Inter-*.ttf）。
       稿子要内嵌这个字体文件，不要用在线字体。 -->

- **字号 × 行高**：`{{TYPE_SCALE}}`
  <!-- 例：display 30/1.2 w700 · title 18/1.3 w600 · body 15/1.45 · caption 13/1.4 · micro 11/1.3
       按「名字 字号/行高 字重」写，字重是常规 400 可以省略。 -->

- **间距**：`{{SPACING}}`
  <!-- 例：xs 4 · sm 8 · md 12 · lg 16 · xl 24 · xxl 32 · screenEdge 16 -->

- **常驻结构的尺寸**（可选）：`{{CHROME_SIZES}}`
  <!-- 例：顶栏高 44、返回键图标 28、底部 Tab 高 56。画每一屏都会用到，写下来省得每次翻代码。 -->

- **已知不走 token 的页面**（可选，用到时补）：`{{TOKEN_EXCEPTIONS}}`
  <!-- 例：某庆祝页 celebration_page.dart 的标题 26/1.2、段间距 26 / 28 是写死的。
       画这些页面照抄代码里的值，交稿时在 doc-header 说明，不算违规。 -->

- **不算违规的值**（可选）：`{{TOKEN_ALLOWED_EXTRA}}`
  <!-- 例：插图 / emoji 占位的字号（实际是图片，尺寸跟图走）；手机框底部安全区留白（画框模拟，不是 App 数值）。
       token_audit.py 仍会列出这些值，交稿时在页头说明即可。 -->

<!-- token_audit.py 读取下面这一行，改 token 时同步改。数字用英文逗号分隔，三组之间用分号。 -->
<!-- tokens: font-size={{FONT_SIZES}}; line-height={{LINE_HEIGHTS}}; space={{SPACES}}; surface={{CARD_SURFACES}} -->
<!-- 例：tokens: font-size=11,13,15,18,24,30; line-height=1,1.2,1.3,1.4,1.45; space=0,4,8,12,16,24,32; surface=#FFFFFF,#F3F1F8 -->
<!-- surface = 代码里允许在上面放白色圆角卡片的页面底色（画布色 + 代码里本来就是「浅底 + 卡片」的页面底色），每个都要有代码出处；可省略，省略则不做底色检查 -->

---

## C. 本项目踩过的坑（初始为空，用一次记一条）

> 这一节是给**未来的自己**看的，不用一开始填。
> 每次发现「代码里的命名骗了你」「需求文档和实现不一致」这类问题，就补一条。
> 真实案例长这样：
> - 某项目 `AppColors.mint` 的实际色值是紫色，是早期改版遗留的命名 —— 读代码不能按常量名猜颜色。
> - 某项目文案方法名叫 `...ProfileTitle`，取出来的字符串却是另一个页面的标题 —— 方法名和内容对不上。

{{GOTCHAS}}
