# 05 — 哈工大教师主页与 HOA / HITCS 课程攻略资源接口

本节整理 `OH-MY-HITA` `plugin-resource` 使用的两套公开/社区资源接口，OpenAPI 3.1 规范见 [`openapi/teacher-resources.openapi.json`](../openapi/teacher-resources.openapi.json)。

---

## 1. 哈工大教师个人主页 (`https://homepage.hit.edu.cn` / 深圳站点 `http://faculty.hitsz.edu.cn`)

无需登录即可访问，支持一校三区（哈尔滨、威海、深圳）教师检索与主页信息解析。深圳专属教师站点 `http://faculty.hitsz.edu.cn` 同时支持 `POST /hompage/findTeachersByName.do`（表单字段 `userName`）以及教师头像 `GET /file/showHP.do?d={teacherId}&w=200&h=200&prevfix=200-`。

### 1.1 按姓名搜索教师

```http
GET https://homepage.hit.edu.cn/hompage/findTeachersByName.do?userName=%E7%8E%8B%E7%A4%BA%E4%BE%8B
X-Requested-With: XMLHttpRequest
```

> **注意拼写坑点**：真实路径为 **`/hompage/findTeachersByName.do`**（少一个字母 `e`，不是 `/homepage/`），请勿自行“纠正”拼写！

- 客户端在发起搜索前通常剔除称谓后缀（`老师`、`教师`、`teacher`、`先生`、`女士`），并支持按中英文逗号拆分多个关键词依次查询（最多保留 30 条）。
- **实测空结果坑点**：当查询姓名无匹配教师时，服务端仍返回 `HTTP 200` 且 `rows` 为空数组 `[]`，但分页元数据 `totalCount` 可能为非零默认值（如 `13`）。因此客户端判断“查无此人”时**必须以 `len(rows) == 0` 为准，切勿依赖 `totalCount`**。
- 响应 JSON：
  ```json
  {
    "rows": [
      {
        "id": "example-teacher-001",
        "userName": "王示例",
        "url": "wangshili",
        "department": "计算机科学与技术学院（深圳）"
      }
    ]
  }
  ```

### 1.2 教师主页基础资料（HTML 解析）

```http
GET https://homepage.hit.edu.cn/{teacherUrl}?id={teacherId}
```

HTML 结构映射：

| CSS 选择器 | 含义 |
| --- | --- |
| `.user-describe` | 个人简介描述 |
| `.user-post` | 职务 / 岗位 |
| `.user-label` | 职称 / 标签 |
| `.user-position` | 所属学院 / 地点 |
| `.cont li` | 联系方式列表（按关键词 `电话`、`地址`、`邮箱` 提取） |

### 1.3 教师分栏正文（HTML 片段）

```http
POST https://homepage.hit.edu.cn/TeacherHome/teacherBody.do
Content-Type: application/x-www-form-urlencoded
X-Requested-With: XMLHttpRequest

id={teacherId}
```

- 解析带有 `data-class` 包含 `tab` 的 `<li>` 标签，跳过英文标签（`ptaben` / `pTabEn`）；
- 以 `data-class` 属性值查找对应元素 ID，若内部包含 `<table>`，将其第一个表格 HTML 作为该栏目内容（如个人简介、研究方向、主讲课程等）。

### 1.4 拼音/关键字检索回退页（HTML）

```http
GET https://homepage.hit.edu.cn/search-teacher-by-phoneticize?condition=%E7%8E%8B%E7%A4%BA%E4%BE%8B
```

当外部跳转或无法直接拿到 `teacherUrl` 时，可引导浏览器打开此公开检索页。

---

## 2. HOA / HITCS 课程攻略与社区共建 API

用于检索与共建哈工大三校区（`shenzhen`、`harbin`、`weihai`）的开源课程攻略仓库（如 HITSZ-OpenAuto / HITCS）。

- **服务基址**：由宿主配置项 `HOA_BASE_URL` 注入（文档与规范中使用占位地址 `https://hoa-api.example.edu.cn`）。
- **请求头**：
  - `Accept: application/json`
  - `Content-Type: application/json`
  - 可选认证头 `X-Api-Key: <configured-value>`（仅在部署启用鉴权时通过环境变量/本地配置注入，严禁提交到代码仓库）。
- **通用响应信封**：`{"ok": true, "data": {...}}`；失败时返回 `{"ok": false, "error": {"code": "...", "message": "..."}}`。

### 2.1 端点列表

| 功能 | 方法与路径 | 请求体 / 查询参数 | 响应要点 |
| --- | --- | --- | --- |
| 搜索课程仓库 | `POST /v1/courses:search` | `{"keyword": "数据结构", "campus": ""}`（`campus` 留空检索三校区） | `data.results[].{org, repo, code, name, repo_type, teachers[], aliases[]}`；`repoName` 拼接为 `"{org}/{repo}"` |
| 读取课程攻略与结构 | `POST /v1/course:read` | `{"target": {"campus": "shenzhen", "course_code": "COMP1001"}, "include_toml": false}` | `data.result.{readme_toml, readme_md, summary}`；`summary` 含 `meta.repo_type`、`sections`、`courses[]`、`teachers[]` |
| 校验 README 与转 TOML | `POST /v1/courses/readme/validate` | `{"repo_name", "course_code", "course_name", "repo_type", "readme_md"}` | `{ok, toml, normalized_readme_md}` |
| 预览课程攻略改动（Dry-Run） | `POST /v1/course:preview` | `{"target": {"campus": "shenzhen", "course_code": "COMP1001"}, "ops": [...]}` | 返回 `data.{result, base}` 预览差异，不创建实际 GitHub PR |
| 提交课程攻略贡献（创建 PR） | `POST /v1/course:submit` | `{"target": {"campus", "course_code", "course_name"?}, "ops": [...], "idempotency_key": "<uuid>"}` | 建议超时 60s（后端需调用 GitHub API）；返回 `data.pr.url` |
| 查询贡献 PR 状态 | `GET /v1/pr:lookup` | Query `org`, `repo`, `number` | `data` 返回 PR 当前状态（如 `state`, `merged`, `url`） |

### 2.2 多课程仓库 (`multi-project`) 解析说明

- 当 `summary.courses` 为空但 `readme_md` 含有 HTML 注释标记 `<!-- TOML-META: repo_type="multi-project" -->` 与 `<!-- TOML-COURSE: code="COMP1001", name="示例课程" -->` 时，客户端可回退解析注释中的课程元数据，并在对应 `## <课程名>` 段落下的 `### 授课教师` 列表中提取教师清单。
- 若仓库模板较稀疏、未返回任何结构化段落，可回退使用默认追加目标列表：`["exam", "lab", "advice", "schedule", "course", "related_links", "misc", "online_resources"]`。
