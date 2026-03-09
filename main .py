import os
import logging
import asyncio
from telegram import Update, constants
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from google import genai
from google.genai import types

# 1. إعداد تسجيل الأخطاء (Logging) بشكل احترافي
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(name)

class SmartFatawaBot:
    def init(self, telegram_token, ai_api_key):
        self.telegram_token = telegram_token
        # تهيئة عميل جوجل (Async)
        self.client = genai.Client(api_key=ai_api_key)
        
        # تعليمات النظام (System Instructions) - تم تدقيقها وتطويرها
        self.system_instructions = (
            "أنت باحث شرعي إسلامي سني (مساعد ذكي). أجِب بناءً على الكتاب والسنة وفهم سلف الأمة. "
            "المصادر: ابن باز، ابن عثيمين، الفوزان، اللجنة الدائمة، إسلام ويب. "
            "القواعد: "
            "1. إذا كانت الإجابة طويلة، استخدم نقاطاً واضحة. "
            "2. ابدأ دائماً بـ 'الحمد لله' أو 'وبعد:'. "
            "3. إذا كان السؤال خارج نطاق الشريعة، اعتذر بلباقة. "
            "4. استخدم تنسيق Markdown لجعل العناوين بخط عريض."
        )
        self.model_name = 'gemini-1.5-flash'

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """ترحيب مخصص ومميز"""
        user_name = update.effective_user.first_name
        welcome_text = (
            f"مرحباً بك يا {user_name} في بوت المساعد الشرعي الذكي 🕋\n\n"
            "يمكنك طرح أسئلتك الفقهية، وسأحاول تلخيص الإجابة لك من مصادرها الموثوقة.\n"
            "تنبيه: الإجابات آلية؛ للمسائل المصيرية استفتِ عالماً مباشرة."
        )
        await update.message.reply_text(welcome_text, parse_mode='Markdown')

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """معالجة الرسائل بذكاء"""
        if not update.message or not update.message.text:
            return

        user_question = update.message.text
        
        # إظهار حالة "يكتب الآن..." (Action)
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=constants.ChatAction.TYPING)
        
        try:
            # طلب الإجابة من Gemini
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=user_question,
                config=types.GenerateContentConfig(
                    system_instruction=self.system_instructions,
                    temperature=0.3, # درجة حرارة منخفضة لضمان دقة الإجابة وعدم التأليف
                )
            )
            
            answer = response.text if response.text else "لم أستطع صياغة إجابة، حاول مرة أخرى."

            # تقسيم الرسالة إذا كانت أطول من حد تيليجرام (4096 حرف)
            if len(answer) > 4000:
                for i in range(0, len(answer), 4000):
                    await update.message.reply_text(answer[i:i+4000])
            else:
                await update.message.reply_text(answer, parse_mode='Markdown')
                
        except Exception as e:
            logger.error(f"Error occurred: {e}")
            await update.message.reply_text("عذراً، واجهت مشكلة في الاتصال بالخادم الشرعي الذكي. حاول مجدداً لاحقاً.")

    def run(self):
        """تشغيل البوت"""
        # بناء التطبيق
        application = Application.builder().token(self.telegram_token).build()

        # إضافة المعالجات (Handlers)
        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), self.handle_message))

        print("--- البوت يعمل الآن على منصة Render بنجاح ---")
        application.run_polling(drop_pending_updates=True)

if name == 'main':
    # جلب المفاتيح من متغيرات البيئة (Environment Variables)
  TOKEN = os.environ.get('TELEGRAM_TOKEN')
    API_KEY = os.environ.get('GEMINI_API_KEY')
    
    if TOKEN and API_KEY:
        bot = SmartFatawaBot(TOKEN, API_KEY)
        bot.run()
    else:
        print("خطأ: لم يتم العثور على TELEGRAM_TOKEN أو GEMINI_API_KEY في الإعدادات!")
