import os
import ssl
import urllib3
import json
import gradio as gr
from dotenv import load_dotenv
from llama_index.embeddings.cohere import CohereEmbedding
from llama_index.llms.cohere import Cohere 
from llama_index.core import Settings, SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter

# תיקון SSL לעבודה חלקה עם סינוני אינטרנט (כמו נטפרי)
ssl._create_default_https_context = ssl._create_unverified_context
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()

# --- הגדרות ליבה של מודלים ---
Settings.embed_model = CohereEmbedding(api_key=os.getenv("COHERE_API_KEY"), model_name="embed-multilingual-v3.0")
llm_model = Cohere(api_key=os.getenv("COHERE_API_KEY"), model="command-r-08-2024")
Settings.llm = llm_model

# --- מבנה האירוע במערכת (Event) ---
class Event:
    def __init__(self, name, payload=None):
        self.name = name          # שם האירוע (למשל: "INPUT_VALIDATED")
        self.payload = payload    # מידע נוסף המועבר עם האירוע (שאילתה, מקטעים וכו')

# --- ארכיטקטורת Event-Driven Workflow המלאה ---
class WorkflowManager:
    def __init__(self, query_engine):
        self.query_engine = query_engine
        self.state = {
            "query": "",
            "route": "",           # נתיב נבחר: "structured" (מתוך ה-JSON) או "semantic" (חיפוש סמנטי)
            "search_attempts": 0,  # מעקב אחר ניסיונות החיפוש
            "results": [],         # תוצאות הביניים שנשלפו
            "response": ""         # התשובה הסופית שתוצג למשתמש
        }

    def start_workflow(self, user_query):
        # איפוס ה-State עבור כל הפעלה חדשה של המערכת
        self.state["query"] = user_query
        self.state["search_attempts"] = 0
        self.state["results"] = []
        self.state["response"] = ""
        self.state["route"] = ""
        
        current_event = Event("START", payload=user_query)
        
        # לולאת האירועים המרכזית (Event Loop) המנווטת את המערכת שלב אחר שלב
        while current_event.name not in ["WORKFLOW_COMPLETE", "WORKFLOW_FAILED"]:
            print(f"⚙️ מעבד אירוע: [{current_event.name}]")
            
            if current_event.name == "START":
                current_event = self.step_validate_input(current_event.payload)
                
            elif current_event.name == "INPUT_VALIDATED":
                current_event = self.step_route_query(current_event.payload)
                
            elif current_event.name == "ROUTE_TO_STRUCTURED":
                current_event = self.step_llm_query_generator(current_event.payload)
                
            elif current_event.name == "ROUTE_TO_SEMANTIC":
                current_event = self.step_retrieve_data(current_event.payload)
                
            elif current_event.name == "RETRY_SEARCH":
                current_event = self.step_retry_retrieval(current_event.payload)
                
            elif current_event.name == "DATA_READY":
                current_event = self.step_generate_response(current_event.payload)
                
            elif current_event.name == "INVALID_INPUT":
                self.state["response"] = f"❌ שגיאה: {current_event.payload}"
                current_event = Event("WORKFLOW_FAILED")
                
            elif current_event.name == "NO_RESULTS_FOUND":
                self.state["response"] = "🔍 מצטער, לא מצאתי מידע רלוונטי בקבצים גם לאחר ניסיון חיפוש מורחב."
                current_event = Event("WORKFLOW_FAILED")

        return self.state["response"]

    # Step 1: ולידציית קלט למניעת קלטים ריקים או קצרים מדי
    def step_validate_input(self, query):
        clean_query = query.strip()
        if len(clean_query) < 2:
            return Event("INVALID_INPUT", "הקלט קצר מדי או ריק. אנא נסי שוב.")
        return Event("INPUT_VALIDATED", clean_query)

    # Step 1.5: מנגנון ניתוב השאילתה (Query Routing)
    def step_route_query(self, query):
        q_lower = query.lower()
        
        # מילים מזהות שרומזות שהמשתמש שואל על רשימות, חוקים, החלטות או אזהרות מובנות
        structured_keywords = [
            "חוקים", "חוק", "הנחיות", "הנחיה", "כללים", "כלל", "rules", "rule",
            "החלטות", "החלטה", "decisions", "decision",
            "אזהרות", "אזהרה", "warnings", "warning", "רשימה", "רשימת", "list"
        ]
        
        should_route_structured = any(keyword in q_lower for keyword in structured_keywords)
        
        if should_route_structured:
            self.state["route"] = "structured"
            print("🎯 [Route Chosen: STRUCTURED] השאלה דורשת שליפה מדויקת מה-JSON המובנה.")
            return Event("ROUTE_TO_STRUCTURED", query)
        else:
            self.state["route"] = "semantic"
            print("🎯 [Route Chosen: SEMANTIC] השאלה כללית ומצריכה חיפוש סמנטי בקבצים.")
            return Event("ROUTE_TO_SEMANTIC", query)

    # Step 2 (Structured): שימוש ב-LLM כדי ליצור שאילתה / פילטר מדויק על קובץ ה-JSON
    def step_llm_query_generator(self, query):
        if not os.path.exists("extracted_data.json"):
            print("⚠️ קובץ extracted_data.json לא נמצא, עובר לחיפוש סמנטי.")
            return Event("ROUTE_TO_SEMANTIC", query)
            
        with open("extracted_data.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            
        items = data.get("items", [])
        
        # יצירת מפת מזהים מצומצמת כדי שה-LLM יוכל לבחור מתוכה בקלות
        items_summary = []
        for item in items:
            items_summary.append({
                "id": item.get("id"),
                "category": item.get("category"),
                "title": item.get("title")
            })
            
        # 1. פנייה ראשונה ל-LLM כדי שישמש כ"יוצר השאילתה" (יבחר את ה-IDs המתאימים)
        prompt = f"""
        בהינתן שאלת המשתמש: "{query}"
        ורשימת מזהי פריטי המידע הבאים מתוך קובץ הנתונים שלנו:
        {json.dumps(items_summary, indent=2, ensure_ascii=False)}
        
        תפקידך להחזיר רשימה של מזהי ה-ID של הפריטים שהכי מתאימים ועוזרים לענות על השאלה.
        עליך להחזיר אך ורק רשימת מזהים בפורמט JSON הבא (רשימת מחרוזות):
        ["id-1", "id-2"]
        
        אין להוסיף שום טקסט, הסבר, או תגיות קוד לפני או אחרי ה-JSON!
        """
        
        try:
            response = llm_model.complete(prompt)
            raw_ids = response.text.strip()
            
            # ניקוי תגיות קוד פוטנציאליות
            if raw_ids.startswith("```json"):
                raw_ids = raw_ids[7:]
            if raw_ids.endswith("```"):
                raw_ids = raw_ids[:-3]
            raw_ids = raw_ids.strip()
            
            target_ids = json.loads(raw_ids)
            print(f"📡 [LLM Query Generator] ה-LLM בחר את מזהי השאילתה הבאים: {target_ids}")
            
            # 2. הרצת השאילתה - שליפת הפריטים המלאים המתאימים מתוך קובץ ה-JSON
            matched_items = [item for item in items if item.get("id") in target_ids]
            
            # גיבוי למקרה שה-LLM לא בחר כלום או שהתרחש פספוס מזהים
            if not matched_items:
                matched_items = items
                
            # 3. פנייה שנייה ל-LLM לצורך ניסוח ועימוד תשובה סופית ומהממת למשתמש
            synthesis_prompt = f"""
            שאלת המשתמש היא: "{query}"
            
            להלן פריטי המידע המדויקים שנשלפו מתוך מסד הנתונים המובנה בהתאם לשאילתה שנוצרה:
            {json.dumps(matched_items, indent=2, ensure_ascii=False)}
            
            תפקידך לנסח תשובה סופית, מפורטת ומקצועית בעברית עבור המשתמש על בסיס הפריטים הללו בלבד.
            התייחס למקורות המידע (שמות הקבצים) בתשובתך בצורה מסודרת ויפה.
            """
            
            final_response = llm_model.complete(synthesis_prompt)
            self.state["response"] = final_response.text.strip()
            return Event("WORKFLOW_COMPLETE")
            
        except Exception as e:
            print(f"⚠️ שגיאה בשאילתת ה-LLM המובנית ({e}), עובר לחיפוש סמנטי כגיבוי.")
            return Event("ROUTE_TO_SEMANTIC", query)

    # Step 2 (Semantic): שליפת מידע מהאינדקס (Retrieval)
    def step_retrieve_data(self, query):
        self.state["search_attempts"] += 1
        retriever = self.query_engine._retriever
        nodes = retriever.retrieve(query)
        
        # סינון מקטעים לפי רמת רלוונטיות (Confidence Score)
        valid_nodes = [node for node in nodes if node.score is not None and node.score > 0.4]
        
        if not valid_nodes or len(valid_nodes) < 1:
            # ולידציית ניתוב זרימה: אם אין מספיק מידע, מריצים שאילתת גיבוי/הרחבה
            if self.state["search_attempts"] < 2:
                print("⚠️ [Confidence נמוך או חוסר תוצאות] מנתב לחיפוש מורחב...")
                return Event("RETRY_SEARCH", query)
            else:
                return Event("NO_RESULTS_FOUND")
        
        self.state["results"] = valid_nodes
        return Event("DATA_READY", valid_nodes)

    # Step 3 (Semantic): ניתוב זרימה - תיקון שאילתה וחיפוש מורחב
    def step_retry_retrieval(self, original_query):
        broad_query = original_query.replace("מהן", "").replace("מה", "").replace("?", "").strip()
        print(f"🔄 מריץ חיפוש מורחב עם השאילתה החדשה: '{broad_query}'")
        return self.step_retrieve_data(broad_query)

    # Step 4 (Semantic): יצירת תשובה על בסיס חיפוש סמנטי (Synthesizing)
    def step_generate_response(self, nodes):
        response = self.query_engine.query(self.state["query"])
        self.state["response"] = str(response)
        return Event("WORKFLOW_COMPLETE")


# --- פונקציית אתחול, חיתוך וביצוע Data Extraction ---
def initialize_system():
    folders = ["./agentic", "./src/data"]
    docs = []
    for f in folders:
        if os.path.exists(f):
            docs.extend(SimpleDirectoryReader(input_dir=f, recursive=True).load_data())
    
    # שלב ג' (חלק 1): חילוץ מידע מובנה לקובץ JSON רק אם הוא אינו קיים במערכת (חיסכון בקריאות API)
    if not os.path.exists("extracted_data.json"):
        print("⏳ קובץ נתונים מובנים לא נמצא. מתחיל חילוץ נתונים (Data Extraction)...")
        all_text = "\n\n".join([doc.text for doc in docs])
        
        prompt = f"""
        אתה אנליסט נתונים מומחה. תפקידך לקרוא את קבצי התיעוד הבאים ולחלץ מתוכם מידע מובנה בפורמט JSON בלבד.
        
        חלץ מתוך הטקסט לפחות 3 פריטים עבור הקטגוריות הבאות:
        - rule (חוקים/הנחיות קשיחות לסוכנים)
        - decision (החלטות טכניות/ארכיטקטוניות שנלקחו)
        - warning (אזהרות, מגבלות או רגישויות)
        
        עליך להחזיר פלט שהוא אך ורק במבנה ה-JSON הבא, ללא שום טקסט הסבר לפני או אחרי ה-JSON:
        {{
          "schema_version": "1.0",
          "items": [
            {{
              "id": "rule-001",
              "category": "rule",
              "title": "כותרת קצרה בעברית",
              "content": "התוכן המלא או הציטוט באנגלית/עברית מהקובץ",
              "source_file": "שם הקובץ שממנו נלקח"
            }}
          ]
        }}

        הטקסט לסריקה:
        {all_text}
        """
        
        try:
            response = llm_model.complete(prompt)
            raw_text = response.text.strip()
            
            # ניקוי תגיות לעבודה יציבה
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]
            raw_text = raw_text.strip()
            
            json_data = json.loads(raw_text)
            
            with open("extracted_data.json", "w", encoding="utf-8") as json_file:
                json.dump(json_data, json_file, indent=2, ensure_ascii=False)
                
            print("✅ חילוץ הנתונים הושלם בהצלחה וקובץ 'extracted_data.json' נשמר!")
            
        except Exception as e:
            print(f"⚠️ הערה: לא ניתן היה לבצע חילוץ אוטומטי מלא באתחול זה ({e}). מייצר קובץ בסיס ריק.")
            fallback_data = {"schema_version": "1.0", "items": []}
            with open("extracted_data.json", "w", encoding="utf-8") as json_file:
                json.dump(fallback_data, json_file, indent=2)
    else:
        print("📂 נמצא קובץ נתונים מובנים קיים 'extracted_data.json'. מדלג על שלב החילוץ וחוסך זמן.")

    # שלב א' (2+3+4): פיצול ל-Chunks, יצירת Embeddings ובניית ה-Vector Store Index
    nodes = SentenceSplitter(chunk_size=512, chunk_overlap=20).get_nodes_from_documents(docs)
    index = VectorStoreIndex(nodes)
    return WorkflowManager(index.as_query_engine())

# הפעלת האתחול
wf_manager = initialize_system()

# --- פונקציית הקישור עבור ממשק ה-UI ---
def run_ui_workflow(question):
    return wf_manager.start_workflow(question)

# --- בניית ממשק המשתמש (Gradio UI) ---
with gr.Blocks(title="Hybrid Event-Driven RAG") as demo:
    gr.Markdown("# ⚡ מנוע סוכנים חכם בארכיטקטורת אירועים וניתוב חכם")
    gr.Markdown("המערכת מנתחת את השאלה ומחליטה אם להפעיל שאילתת LLM ישירה על ה-JSON המובנה או להפעיל חיפוש סמנטי.")
    
    with gr.Row():
        input_text = gr.Textbox(label="הקלידי שאלה על הפרויקט:", placeholder="למשל: תן לי רשימה של כל החוקים בפרויקט")
    
    with gr.Row():
        output_text = gr.Textbox(label="תשובת המערכת (לאחר מעבר ב-Workflow מנוהל וניתוב חכם):", interactive=False)
    
    submit_btn = gr.Button("הפעל Workflow")
    submit_btn.click(fn=run_ui_workflow, inputs=input_text, outputs=output_text)

if __name__ == "__main__":
    demo.launch()









