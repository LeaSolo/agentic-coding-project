# Agentic Coding Support Files

This folder contains metadata and prompt files meant for Agentic Coding tools and custom Copilot workflows.

Included files:

- `AGENTS.md` - agent definitions and use cases
- `project.instructions.md` - task instructions for AI helpers
- `project.prompt.md` - a reusable prompt for agent behavior
- `project.agent.md` - metadata describing a sample agent persona

## Usage

These files can be used by tools that recognize Copilot prompt/instruction formats or custom agent specifications.
⚡ Hybrid Event-Driven RAG System for Agentic Workflows

מערכת RAG היברידית חכמה המבוססת על ארכיטקטורת אירועים (Event-Driven) לניהול ותשאול קבצי תיעוד והנחיות של סוכני קידוד עצמאיים (כמו Cursor, Claude Code ו-Kiro).

המערכת פותרה את בעיית החיפוש הסמנטי המסורתי על ידי חלוקה חכמה לניהול אירועים, חילוץ מידע מובנה באתחול (Data Extraction), וניתוב שאילתות דינמי (Query Routing) המאפשר ל-LLM לקבוע באופן מובנה אילו נתונים לשלוף.

🏗️ ארכיטקטורת המערכת (Workflow Architecture)

המערכת בנויה כ-Workflow מנוהל אירועים (Event-Driven Loop) השומר על State מרכזי ועובר בין ה-Steps השונים באמצעות שיגור אירועים (Events).

graph TD
    A[Start: User Query] --> B(Step: Validate Input)
    B -- Invalid Input --> C[Event: INVALID_INPUT / FAILED]
    B -- Valid Input --> D(Step: Route Query)
    
    D -- Structured Keywords Found --> E[Event: ROUTE_TO_STRUCTURED]
    D -- Open-ended Question --> F[Event: ROUTE_TO_SEMANTIC]
    
    E --> G(Step: LLM Query Generator)
    G --> H[Load extracted_data.json]
    H --> I[LLM Selects IDs - Query]
    I --> J[Synthesize Final Response]
    J --> K[Event: WORKFLOW_COMPLETE]
    
    F --> L(Step: Retrieve Data)
    L -- Confidence Score < 0.4 --> M[Event: RETRY_SEARCH]
    M --> N(Step: Retry Retrieval - Broad Query)
    N --> O(Step: Generate Response)
    L -- Confidence Score >= 0.4 --> O
    O --> K


✨ פיצ'רים מרכזיים במערכת

Event-Driven Workflow Manager: מעבר נקי בין צעדים על בסיס אירועים המשוגרים בזמן אמת, כולל ניהול מדינת ריצה (State).

Structured Data Extraction (שלב ג'): באתחול המערכת, מתבצעת סריקה מלאה של קבצי ה-Markdown וחילוץ אוטומטי של חוקים (rules), החלטות ארכיטקטורה (decisions), ואזהרות (warnings) לקובץ extracted_data.json.

Smart Query Router (ניתוב חכם): המערכת מזהה האם השאילתה דורשת שליפה רשימתית מדויקת או חיפוש סמנטי.

LLM Query Generator: במקרה של ניתוב מובנה, המערכת נותנת ל-LLM עצמו לייצר את השאילתה (לבחור את מזהי ה-IDs המתאימים) מתוך ה-JSON לקבלת 100% דיוק וכיסוי ללא פספוסים.

מנגנון תיקון וניסוח מחדש (Self-Correction & Retry): אם החיפוש הסמנטי מחזיר רמת ביטחון (Confidence score) נמוכה מ-0.4, המערכת מריצה אוטומטית שאילתה מורחבת ומשופרת.

🛠️ טכנולוגיות בשימוש

LlamaIndex: לטעינה, חיתוך (Chunking) ואינדוקס המסמכים.

Cohere (command-r-08-2024): המוח המרכזי לניסוח, ניתוב וחילוץ.

Cohere Multilingual Embedding (embed-multilingual-v3.0): הטמעת משפטים ברמה גבוהה ותמיכה מושלמת בעברית ובאנגלית.

Gradio: ממשק משתמש (UI) מודרני, נקי וקל לתפעול.

🚀 הוראות הרצה

התקנת תלויות:

pip install llama-index llama-index-embeddings-cohere llama-index-llms-cohere python-dotenv gradio pydantic urllib3


הגדרת משתני סביבה:
צרי קובץ בשם .env בתיקיית השורש והוסיפי את מפתח ה-API של Cohere:

COHERE_API_KEY="your_cohere_api_key_here"


הרצת היישום:

python main.py


פתחי את הדפדפן בכתובת שתוצג בטרמינל (לרוב http://127.0.0.1:7860).

🙋 דוגמאות לשאלות שניתן לשאול בממשק

שאילתות מובנות (מנותבות אוטומטית ל-JSON):

"תן לי רשימה של כל החוקים והכללים בפרויקט."

"אילו החלטות טכניות התקבלו במהלך פיתוח הסוכנים?"

"האם יש אזהרות או דברים רגישים שצריך להיזהר מהם?"

שאילתות סמנטיות (חיפוש סמנטי באינדקס):

"מה תפקידו של סוכן ה-doc-writer?"

"איך כותבים טסטים חדשים בפרויקט לפי ההנחיות?"