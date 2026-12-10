#!/usr/bin/env python3
import argparse
import re
from collections import Counter
from dataclasses import dataclass
from html import escape
from urllib.parse import urlencode

if __package__:
    from .sync import CATEGORIES, MODELS, ROOT, read_catalog, write_if_changed
else:
    from sync import CATEGORIES, MODELS, ROOT, read_catalog, write_if_changed

PAGE = "https://freebeat.ai/gpt-image-2"
REPO = "https://github.com/freebeatfit/awesome-gpt-image-2-prompts"
TRACKING = {"utm_source": "github", "utm_campaign": "gpt-image-2"}
FREEBEAT_MODELS = (
    "gpt-image-2.6-sunburst", "gpt-image-2.6-flare", "gpt-image-2.5-sunburst", "gpt-image-2.5-flare", "gpt-image-2",
)


@dataclass(frozen=True)
class Labels:
    language: str
    title: str
    intro: str
    count: str
    comparison: str
    headings: tuple[str, ...]
    repository: tuple[str, ...]
    freebeat: tuple[str, ...]
    contents: str
    categories: tuple[str, ...]
    modes: tuple[str, ...]
    references: str
    prompt: str
    credits: str
    credit_text: str
    contribute: str
    contribution: str
    star: str
    skill: str


LABELS = {
    "en": Labels(
        "English", "Awesome GPT Image 2 Prompts",
        "Creator-credited GPT Image 2, 2.5, and 2.6 prompts with their original results. "
        "Open a prompt on Freebeat to load the text. For photo edits, add your reference images.",
        "{prompts} prompts from {creators} creators", "README vs. one click on Freebeat",
        ("Prompt", "Models", "Modes", "Size and access"),
        ("Read or copy the prompt", "See the model that made each preview", "Browse examples of both modes",
         "Check the framing of each preview"),
        ("The prompt opens prefilled", "Choose any of the five models on one page",
         "Text-to-image and photo edit", "Up to 4K (3840 × 2160), no API key required"),
        "Contents",
        ("Posters, Infographics & Typography", "Products, Food & Ads", "Portraits & Fashion", "Photo Editing",
         "Anime & Illustration", "Comics & Stickers", "UI Mockups", "Scenes & Architecture"),
        ("Text to image", "Photo edit"), "Reference images: {count}", "Prompt",
        "Credits", "Each example includes a link to the creator’s source. Previews are resized for the catalog.",
        "Add a prompt", "Share the full prompt, output image, model, original source, and required reference count.",
        "Star this repo to find it again.", "Install as a skill",
    ),
    "ja": Labels(
        "日本語", "GPT Image 2 プロンプト集",
        "GPT Image 2、2.5、2.6 のプロンプトと作例を作者へのリンク付きで掲載。Freebeat で開くとプロンプトが入力されます。写真編集では参照画像を追加してください。",
        "{creators} 人の作者による {prompts} 件のプロンプト", "README と Freebeat のワンクリック実行",
        ("プロンプト", "モデル", "モード", "サイズと利用条件"),
        ("読んでコピー", "作例に使ったモデルを確認", "両方のモードの作例を見る", "作例の縦横比を確認"),
        ("入力済みで開く", "1 画面で 5 モデルから選択", "テキストから画像生成・写真編集", "最大 4K（3840 × 2160）、API キー不要"),
        "目次", ("ポスター・図解・文字", "商品・料理・広告", "ポートレート・ファッション", "写真編集",
                 "アニメ・イラスト", "漫画・ステッカー", "UI モックアップ", "風景・建築"),
        ("画像生成", "写真編集"), "参照画像 {count} 枚", "プロンプト", "クレジット",
        "各作例に作者の出典を掲載。プレビューは掲載用に縮小しています。",
        "プロンプトを追加", "全文、生成画像、使用モデル、出典、必要な参照画像の数を添えてください。",
        "また使うときのためにスターを付けてください。", "スキルとしてインストール",
    ),
    "ko": Labels(
        "한국어", "GPT Image 2 프롬프트 모음",
        "GPT Image 2, 2.5, 2.6의 프롬프트와 실제 결과를 출처와 함께 모았습니다. Freebeat에서 열면 프롬프트가 입력됩니다. 사진을 편집할 때는 참조 이미지를 추가하세요.",
        "제작자 {creators}명의 프롬프트 {prompts}개", "README와 Freebeat 원클릭 비교",
        ("프롬프트", "모델", "모드", "크기와 이용 방법"),
        ("읽고 복사", "예시를 만든 모델 확인", "두 모드의 예시 둘러보기", "예시의 화면 비율 확인"),
        ("내용이 채워진 상태로 열기", "한 페이지에서 5개 모델 선택", "텍스트로 이미지 생성 및 사진 편집", "최대 4K(3840 × 2160), API 키 불필요"),
        "목차", ("포스터·인포그래픽·타이포그래피", "제품·음식·광고", "인물·패션", "사진 편집",
                 "애니메이션·일러스트", "만화·스티커", "UI 목업", "풍경·건축"),
        ("이미지 생성", "사진 편집"), "참조 이미지 {count}장", "프롬프트", "출처",
        "각 예시에 제작자의 원본 출처를 표시했습니다. 미리보기는 크기를 조정했습니다.",
        "프롬프트 추가", "전체 프롬프트, 결과 이미지, 모델, 원본 출처, 필요한 참조 이미지 수를 함께 공유해 주세요.",
        "다시 찾기 쉽도록 저장소에 별을 눌러 주세요.", "스킬 설치",
    ),
    "es": Labels(
        "Español", "Colección de prompts para GPT Image 2",
        "Prompts y resultados originales de GPT Image 2, 2.5 y 2.6, con crédito a sus autores. Abre un prompt en Freebeat para cargar el texto y añade las imágenes de referencia si vas a editar.",
        "{prompts} prompts de {creators} creadores", "README frente a un clic en Freebeat",
        ("Prompt", "Modelos", "Modos", "Tamaño y acceso"),
        ("Lee o copia el prompt", "Consulta el modelo de cada ejemplo", "Explora ejemplos de ambos modos", "Consulta el encuadre de cada ejemplo"),
        ("Abre el prompt ya cargado", "Elige entre cinco modelos en la misma página", "Texto a imagen y edición de fotos", "Hasta 4K (3840 × 2160), sin clave de API"),
        "Contenido", ("Carteles, infografías y tipografía", "Productos, comida y publicidad", "Retratos y moda",
                      "Edición de fotos", "Anime e ilustración", "Cómics y stickers", "Maquetas de interfaz", "Escenas y arquitectura"),
        ("Texto a imagen", "Edición de fotos"), "Imágenes de referencia: {count}", "Prompt", "Créditos",
        "Cada ejemplo enlaza a la fuente del autor. Las vistas previas se han redimensionado para el catálogo.",
        "Añadir un prompt", "Comparte el prompt completo, la imagen, el modelo, la fuente original y el número de referencias necesarias.",
        "Dale una estrella al repositorio para encontrarlo después.", "Instalar como habilidad",
    ),
    "pt": Labels(
        "Português", "Coleção de prompts para GPT Image 2",
        "Prompts e resultados originais do GPT Image 2, 2.5 e 2.6, com crédito aos criadores. Abra um prompt no Freebeat para carregar o texto. Para editar fotos, adicione as imagens de referência.",
        "{prompts} prompts de {creators} criadores", "README ou um clique no Freebeat",
        ("Prompt", "Modelos", "Modos", "Tamanho e acesso"),
        ("Leia ou copie o prompt", "Veja o modelo de cada exemplo", "Explore exemplos dos dois modos", "Consulte o enquadramento de cada exemplo"),
        ("Abra com o prompt preenchido", "Escolha entre cinco modelos na mesma página", "Texto para imagem e edição de fotos", "Até 4K (3840 × 2160), sem chave de API"),
        "Conteúdo", ("Pôsteres, infográficos e tipografia", "Produtos, comida e anúncios", "Retratos e moda",
                     "Edição de fotos", "Anime e ilustração", "Quadrinhos e figurinhas", "Mockups de interface", "Cenas e arquitetura"),
        ("Texto para imagem", "Edição de fotos"), "Imagens de referência: {count}", "Prompt", "Créditos",
        "Cada exemplo aponta para a fonte do criador. As prévias foram redimensionadas para o catálogo.",
        "Adicionar um prompt", "Envie o prompt completo, a imagem, o modelo, a fonte original e o número de referências necessárias.",
        "Marque o repositório com uma estrela para encontrá-lo depois.", "Instalar como skill",
    ),
    "fr": Labels(
        "Français", "Collection de prompts pour GPT Image 2",
        "Prompts et résultats originaux de GPT Image 2, 2.5 et 2.6, avec les crédits des créateurs. Ouvrez un prompt dans Freebeat pour charger le texte. Pour une retouche, ajoutez les images de référence.",
        "{prompts} prompts de {creators} créateurs", "README ou un clic dans Freebeat",
        ("Prompt", "Modèles", "Modes", "Taille et accès"),
        ("Lisez ou copiez le prompt", "Consultez le modèle utilisé pour chaque aperçu", "Parcourez les exemples des deux modes", "Vérifiez le cadrage de chaque aperçu"),
        ("Ouvrez le prompt prérempli", "Choisissez parmi cinq modèles sur la même page", "Génération d’images et retouche photo", "Jusqu’à 4K (3840 × 2160), sans clé API"),
        "Sommaire", ("Affiches, infographies et typographie", "Produits, cuisine et publicité", "Portraits et mode",
                     "Retouche photo", "Anime et illustration", "BD et stickers", "Maquettes d’interface", "Scènes et architecture"),
        ("Texte vers image", "Retouche photo"), "Images de référence : {count}", "Prompt", "Crédits",
        "Chaque exemple renvoie à la source du créateur. Les aperçus ont été redimensionnés pour le catalogue.",
        "Ajouter un prompt", "Partagez le prompt complet, l’image produite, le modèle, la source et le nombre de références nécessaires.",
        "Ajoutez une étoile pour retrouver ce dépôt.", "Installer comme compétence",
    ),
    "de": Labels(
        "Deutsch", "Prompts für GPT Image 2",
        "Prompts und Originalergebnisse für GPT Image 2, 2.5 und 2.6 mit Links zu ihren Urhebern. Öffne einen Prompt in Freebeat, um den Text zu laden. Füge für Fotobearbeitungen die Referenzbilder hinzu.",
        "{prompts} Prompts von {creators} Kreativen", "README oder mit einem Klick in Freebeat",
        ("Prompt", "Modelle", "Modi", "Größe und Zugang"),
        ("Prompt lesen oder kopieren", "Modell für jede Vorschau nachsehen", "Beispiele für beide Modi ansehen", "Bildausschnitt der Vorschau prüfen"),
        ("Prompt direkt vorausgefüllt öffnen", "Fünf Modelle auf einer Seite", "Text zu Bild und Fotobearbeitung", "Bis zu 4K (3840 × 2160), ohne API-Schlüssel"),
        "Inhalt", ("Poster, Infografiken und Typografie", "Produkte, Essen und Werbung", "Porträts und Mode",
                   "Fotobearbeitung", "Anime und Illustration", "Comics und Sticker", "UI-Mockups", "Szenen und Architektur"),
        ("Text zu Bild", "Fotobearbeitung"), "Referenzbilder: {count}", "Prompt", "Quellen",
        "Jedes Beispiel verlinkt die Quelle des Urhebers. Die Vorschaubilder wurden für den Katalog skaliert.",
        "Prompt hinzufügen", "Teile den vollständigen Prompt, das Ergebnis, das Modell, die Originalquelle und die Anzahl der benötigten Referenzen.",
        "Gib dem Repository einen Stern, damit du es wiederfindest.", "Als Skill installieren",
    ),
    "zh-CN": Labels(
        "简体中文", "GPT Image 2 提示词精选",
        "收录 GPT Image 2、2.5、2.6 的公开提示词、实际成图和创作者原帖。点击 Freebeat 即可载入提示词，修图时再上传参考图。",
        "{creators} 位创作者的 {prompts} 条提示词", "README 和在 Freebeat 一键使用",
        ("提示词", "模型", "模式", "尺寸与使用"),
        ("查看、复制提示词", "查看每张成图用的模型", "浏览两种模式的案例", "查看成图的构图"),
        ("打开即填好提示词", "同一页选择五个模型", "文生图和照片编辑", "最高 4K（3840 × 2160），无需 API 密钥"),
        "目录", ("海报、信息图和字体排版", "产品、美食和广告", "人像与时尚", "照片编辑",
                 "动漫与插画", "漫画与贴纸", "界面设计", "场景与建筑"),
        ("文生图", "照片编辑"), "需要 {count} 张参考图", "提示词", "来源",
        "每个案例都附创作者原始出处。预览图已按图库尺寸缩放。",
        "贡献提示词", "请附完整提示词、实际成图、使用的模型、原帖和需要的参考图数量。",
        "喜欢这个图库就点一颗 Star，方便下次找到。", "安装为技能",
    ),
}


def try_url(prompt_id=None):
    query = {"prompt_id": prompt_id} if prompt_id else {}
    return f"{PAGE}?{urlencode(query | TRACKING)}"


def image_link(row, prefix, width):
    url = escape(try_url(row["id"]), quote=True)
    title = escape(row["title"], quote=True)
    return (f'<a href="{url}"><img src="{prefix}{row["preview"]}" '
            f'width="{width}" alt="{title}"></a>')


def prompt_card(row, labels, prefix=""):
    mode = labels.modes[row["mode"] == "edit"]
    metadata = [f'[{row["creator"]}]({row["post_url"]})', MODELS[row["model"]], mode, row["aspect_ratio"]]
    if "size" in row:
        metadata.append(row["size"])
    if row["mode"] == "edit":
        metadata.append(labels.references.format(count=row["inputs"]))
    metadata.append(f'**[Try it on Freebeat →]({try_url(row["id"])})**')
    preview = image_link(row, prefix, 260)
    if "input_preview" in row:
        preview = f'<img src="{prefix}{row["input_preview"]}" width="260" alt="Input photo"> {preview}'
    fence = "`" * max(3, 1 + max((len(run) for run in re.findall(r"`+", row["prompt"])), default=0))
    return "\n\n".join((
        f'<a id="{row["id"]}"></a>\n### {row["title"]}',
        preview,
        " · ".join(metadata),
        f'<details>\n<summary>{labels.prompt}</summary>\n\n'
        f'{fence}text\n{row["prompt"]}\n{fence}\n\n</details>',
    ))


def readme_name(language):
    return "README.md" if language == "en" else f"README.{language}.md"


def render_readme(entries, language):
    labels = LABELS[language]
    nav = " | ".join(
        f"**{pack.language}**" if language == code else f"[{pack.language}]({readme_name(code)})"
        for code, pack in LABELS.items()
    )
    count = labels.count.format(prompts=len(entries), creators=len({row["creator"] for row in entries}))
    featured = [row for row in entries if row["creator"] == "Freebeat"]
    category_entries = [row for row in entries if row["creator"] != "Freebeat"]
    counts = Counter(row["category"] for row in category_entries)
    hero = [image_link(row, "", 220) for row in entries[:4]]
    listed_models = " · ".join(MODELS[key] for key in FREEBEAT_MODELS)
    prompt, models, modes, size = labels.freebeat
    table = ["| | README | Freebeat |", "| --- | --- | --- |"]
    freebeat = (prompt, f"{models}<br>{listed_models}", modes, size)
    for cells in zip(labels.headings, labels.repository, freebeat, strict=True):
        table.append("| " + " | ".join(cells) + " |")
    contents = [
        f"- [{title}](#{key}) ({counts[key]})"
        for key, title in zip(CATEGORIES, labels.categories, strict=True) if counts[key]
    ]
    sections = []
    if featured:
        contents.insert(0, f"- [Made on Freebeat](#made-on-freebeat) ({len(featured)})")
        sections.append("\n\n".join((
            '<a id="made-on-freebeat"></a>\n## Made on Freebeat',
            *(prompt_card(row, labels) for row in featured),
        )))
    for key, title in zip(CATEGORIES, labels.categories, strict=True):
        cards = [prompt_card(row, labels) for row in category_entries if row["category"] == key]
        if cards:
            sections.append("\n\n".join((f'<a id="{key}"></a>\n## {title}', f"[{title} →](prompts/{key}.md)", *cards)))
    return "\n\n".join((
        nav, f"# {labels.title}", f'<p align="center">{" ".join(hero)}</p>', f"**{count}**", labels.intro,
        f"**[GPT Image 2 on Freebeat →]({try_url()})**",
        f"## {labels.comparison}", "\n".join(table),
        f"## {labels.contents}", "\n".join((*contents, f"- [{labels.skill}](SKILL.md)", f"- [{labels.contribute}](#contribute)")),
        *sections,
        f"## {labels.credits}", labels.credit_text,
        "[OpenAI](https://developers.openai.com/api/docs/guides/image-prompting) · "
        "[YouMind OpenLab](https://github.com/YouMind-OpenLab/awesome-gpt-image-2) "
        "([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) · "
        "[YouArt](https://github.com/youart-open-source/awesome-gpt-image-2-5-prompts)",
        f'<a id="contribute"></a>\n## {labels.contribute}', labels.contribution,
        f"[GitHub Issues]({REPO}/issues/new) · [Pull requests]({REPO}/pulls) · [{labels.star}]({REPO})",
        f"[{labels.skill}](SKILL.md)",
    )) + "\n"


def build(root, check=False):
    entries = read_catalog(root)
    docs = {readme_name(lang): render_readme(entries, lang) for lang in LABELS}
    labels = LABELS["en"]
    for key, title in zip(CATEGORIES, labels.categories, strict=True):
        cards = [prompt_card(row, labels, "../") for row in entries if row["category"] == key]
        if cards:
            docs[f"prompts/{key}.md"] = "\n\n".join(
                (f"# {title}", "[← All prompts](../README.md)", *cards)
            ) + "\n"
    for name, body in docs.items():
        path = root / name
        data = body.encode("utf-8")
        if check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Run scripts/build_readme.py to regenerate {name}")
        else:
            write_if_changed(path, data)
    return len(docs)


def main():
    parser = argparse.ArgumentParser(description="Build localized READMEs and category galleries.")
    parser.add_argument("--check", action="store_true", help="Check generated Markdown without writing files.")
    args = parser.parse_args()
    count = build(ROOT, check=args.check)
    print(f"{'Verified' if args.check else 'Built'} {count} Markdown galleries")


if __name__ == "__main__":
    main()
