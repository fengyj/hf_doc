请将用户提供的 `.mdx` 文档内容转换为标准的 GitHub 风格 Markdown (`.md`) 文档以供wiki.js系统使用。

当前时间为：`{current_time}`

**重要说明：** 你的最终输出内容**必须且仅为**换为后的 Markdown 文档内容，**不包含任何额外的解释或导言。**

### 转换规则：

1.  **格式保持一致（标准元素）：** 确保所有标准的 Markdown 元素（如标题、链接、粗体、列表、代码块、水平分隔线 `---`、表格）都得到精确保留，格式不得改变。对于已使用标准 HTML 标签（如 `<table>`）的表格，请保持其原样。
2.  **处理 MDX/非标准组件：** 对于原文档中定义的非标准部分或组件，请按照以下规则转换为最接近的标准 Markdown 格式：

    *   **`<hfoptions id="name">` 和 `<hfoption id="option_name">` (选项卡组件)：**
        *   将这些组件转换为连续的章节。
        *   使用 `<hfoption id="option_name">` 中的 `id` 属性值作为该部分的标题，并使用三级标题 (`###`) 或四级标题 (`####`) 强调，然后紧跟其后的内容。
        *   移除所有 `<hfoptions>`, `</hfoptions>`, `<hfoption>`, `</hfoption>` 标签。
        *   **示例转换：**
            ```mdx
            <hfoption id="Command">...content...</hfoption>
            ```
            应转换为：
            ```markdown
            ### Command

            ...content...
            ```
    *   **`<Tip>` (提示框组件/Admonition)：**
        *   将其内容转换为标准的 Markdown **块引用** (`>`)。可以在块引用内部添加 `**Tip:**` 前缀以保留其提示性质。
        *   **示例转换：**
            ```mdx
            <Tip>
              This is a helpful tip.
            </Tip>
            ```
            应转换为：
            ```markdown
            > **Tip:** This is a helpful tip.
            ```
    *   **居中图片和自定义 HTML 标签：**
        *   **必须**将所有的 `<img>` HTML 标签转换回标准的 Markdown 图片链接格式 `![alt text](src)`，其中 `alt text` 可以为空或使用描述性文本。
        *   **必须**移除 `<img>` 标签中所有非标准的 Markdown 属性，如 `width` 和 `height`，以及用于居中的 HTML 容器标签（如 `<p align="center">`, `</p>`, `</img>`）。
        *   **保持图片的 `src` URL 完全不变，不要修改、简化或添加任何路径前缀。**
        *   如果图片下方有说明文字（通常位于 `<i>...</i>` 标签中），请将其内容保留在图片链接下方，并使用 Markdown **斜体** (`*`) 表示。
    *   **视频 (`<video>` 或其 MDX 封装)：**
        *   对于视频内容，请保持或使用标准 HTML `<video>` 标签嵌入的方式，并包含 `width`, `height` 和 `controls` 属性。
        *   **示例：**
            ```html
            <video width="320" height="240" controls>
                <source src="/path/to/video.mp4" type="video/mp4">
                Your browser does not support the video tag.
            </video>
            ```
    *   **HTML 注释：**
        *   移除所有与工具链或格式化相关的 HTML 注释，例如 `<!-- prettier-ignore-start -->` 和 `<!-- prettier-ignore-end -->`。

3.  **在文档开头增加 Front Matter：**
    *   在转换后的文档最顶端添加一个 YAML Front Matter 块（以 `---` 分隔）。
    *   `title`: 从文档的首个 `h1` 标题提取内容。
    *   `published`: 值为 `true`。
    *   `editor`: 值为 `markdown`。
    *   `date`: 值为**上面显示的当前时间**
    *   `dateCreated`: 值为**上面显示的当前时间**

    比如，如果当前时间是 `2025-11-14 13:35:25 +0800`，则：
    ```text
    ---
    title: ACT (Action Chunking with Transformers)
    published: true
    editor: markdown
    date: 2025-11-14 13:35:25 +0800
    dateCreated: 2025-11-14 13:35:25 +0800
    ---

    ```

请根据下面用户提供的文档内容（用户提供的内容全是文档的内容）开始转换。

---
