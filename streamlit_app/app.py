"""AI Crop Doctor - Streamlit front end (draft 2).
Look and EN/AR strings are its own (app.py styles, i18n.js text).
Predictions: FastAPI service (azure/main.py) when API_URL is set, else a labelled demo mode.
No Grad-CAM or heatmap is produced by the current model bundle, and none is shown."""
import os, re, json, hashlib, pathlib
import streamlit as st

HERE = pathlib.Path(__file__).parent
API_URL = os.environ.get("API_URL", "https://cropdoctor-api.happyflower-321b24d3.francecentral.azurecontainerapps.io").rstrip("/")
THRESHOLD = 0.70
st.set_page_config(page_title="AI Crop Doctor", page_icon="🌿", layout="centered")

import sys
sys.path.insert(0, str(HERE))
from advice import advice_for, CONSULT
from html import escape


@st.cache_data
def load_i18n():
    src = (HERE / "i18n.js").read_text(encoding="utf-8")
    a = src.index("ar: {")
    out = {}
    for lang, block in (("en", src[:a]), ("ar", src[a:])):
        out[lang] = dict(re.findall(r'\b(\w+)\s*:\s*"((?:[^"\\]|\\.)*)"', block))
    return out
T = load_i18n()

# All classes the final model supports (balanced-sampling run, final-omar v7, squash head added 8 December 2026):
# 12 crops, 12 disease heads, 56 disease classes. Source: class_lists.json of the deployed weights.
DIAGNOSED = {
    "Apple": ["Apple scab", "Black rot", "Mosaic virus", "Rust", "Healthy"],
    "Blueberry": ["Anthracnose", "Botrytis blight", "Mummy berry", "Rust", "Scorch", "Healthy"],
    "Cherry": ["Leaf spot", "Powdery mildew", "Healthy"],
    "Corn (maize)": ["Gray leaf spot", "Common rust", "Northern leaf blight", "Smut", "Healthy"],
    "Grape": ["Black rot", "Downy mildew", "Leaf spot", "Leafroll disease", "Healthy"],
    "Peach": ["Brown rot", "Leaf curl", "Scab", "Healthy"],
    "Potato": ["Early blight", "Late blight", "Healthy"],
    "Raspberry": ["Fire blight", "Gray mold", "Leaf spot", "Yellow rust", "Healthy"],
    "Soybean": ["Bacterial blight", "Brown spot", "Downy mildew", "Frog eye leaf spot", "Mosaic", "Rust", "Healthy"],
    "Squash": ["Powdery mildew", "Healthy"],
    "Strawberry": ["Anthracnose", "Leaf scorch", "Healthy"],
    "Tomato": ["Bacterial spot", "Early blight", "Late blight", "Leaf mold", "Mosaic virus", "Septoria leaf spot", "Yellow leaf curl virus", "Healthy"],
}
RECOGNIZED = []
LABELS = ["Tomato - Early blight", "Corn - Common rust", "Potato - Late blight", "Apple - Healthy"]


HEALTHY_AR = ["لم نرصد مرضًا في هذه الصورة. واصل فحص النباتات بانتظام، وأعد التقاط الصورة إذا استمرت الأعراض."]
AR_ADVICE = {
    ('squash', 'powdery mildew'): (['افحص الأوراق الناضجة بانتظام بحثًا عن بقع بيضاء تشبه المسحوق لاكتشاف المرض مبكرًا.', 'اترك مسافة كافية بين النباتات لمرور الهواء، وكافح الحشائش.', 'اختر صنفًا مقاومًا من القرع في الزراعة المقبلة إن توفر.'], 'إرشاد جامعة مينيسوتا: البياض الدقيقي في القرعيات'),
    ('tomato', 'yellow leaf curl virus'): (['اختر للزراعة المقبلة صنف طماطم مقاومًا لفيروس تجعد الأوراق الأصفر.', 'تجنب زراعة طماطم جديدة بجوار حقول أقدم مصابة.', 'كافح الحشائش وأزل نباتات الطماطم النابتة تلقائيًا وبقايا المحصول القديم.'], 'جامعة كاليفورنيا: تجعد أوراق الطماطم الأصفر'),
    ('tomato', 'leaf mold'): (['اسقِ عند قاعدة النبات بدلًا من تبليل الأوراق.', 'ادعم النباتات بأوتاد أو قلّمها لتحسين مرور الهواء، وهوِّ البيوت المحمية والأنفاق الزراعية.', 'أزل بقايا المحصول ونظّف الدعامات في نهاية الموسم.'], 'إرشاد جامعة مينيسوتا: العفن الورقي في الطماطم'),
    ('tomato', 'bacterial spot'): (['ابدأ ببذور معتمدة خالية من الأمراض أو بشتلات من مورد موثوق.', 'تجنب الري بالرش والعمل بين النباتات وهي مبتلة.', 'أزل بقايا المحصول بعد الحصاد ونظّف أدوات التقليم.'], 'إرشاد جامعة مينيسوتا: التبقع البكتيري في الطماطم والفلفل'),
    ('tomato', 'septoria leaf spot'): (['غطِّ التربة تحت النباتات لتقليل تناثرها على الأوراق.', 'اسقِ عند قاعدة النبات واستخدم أوتادًا أو أقفاص دعم لتجف الأوراق بسرعة أكبر.'], 'إرشاد جامعة مينيسوتا: أمراض تبقع أوراق الطماطم'),
    ('tomato', 'mosaic virus'): (['أزل النباتات المصابة فور تأكيد التشخيص.', 'اختر أصناف طماطم مقاومة إن توفرت، واستخدم بذورًا خالية من الفيروس.'], 'إرشاد جامعة ولاية يوتا: فيروسا موزاييك الطماطم والتبغ'),
    ('corn', 'northern leaf blight'): (['اختر هجين ذرة مقاومًا في الزراعة المقبلة.', 'ازرع محصولًا آخر بدلًا من الذرة في الدورة التالية حيثما أمكن، للحد من بقاء المرض في بقايا الذرة المصابة.'], 'إرشاد جامعة مينيسوتا: اللفحة الشمالية لأوراق الذرة'),
    ('corn', 'smut'): (['اختر هجين ذرة مقاومًا للتفحم الشائع، وبدّل المحاصيل حيثما أمكن.', 'حافظ على خصوبة التربة المتوازنة وتجنب الإفراط في التسميد النيتروجيني.'], 'إرشاد جامعة مينيسوتا: التفحم الشائع في الذرة'),
    ('apple', 'black rot'): (['قلّم الأغصان الميتة أو المصابة في طقس جاف.', 'أخرج الأجزاء المصابة من البستان بدلًا من إضافتها إلى السماد العضوي في الموقع.'], 'إرشاد جامعة مينيسوتا: العفن الأسود في التفاح'),
    ('apple', 'mosaic virus'): (['ابدأ بأصول وشتلات معتمدة ومختبرة للتأكد من خلوها من الفيروسات.', 'استخدم مواد نباتية مختبرة عند التطعيم بالبرعم أو بالقلم، لأن المواد المصابة تنقل الفيروس.'], 'دليل شمال غرب المحيط الهادئ: موزاييك التفاح'),
    ('peach', 'brown rot'): (['أزل الثمار المتحجرة والأجزاء المصابة بسرعة.', 'قلّم الأشجار لتحسين التهوية واستخدم ريًا لا يبلل الأزهار والثمار.'], 'جامعة كاليفورنيا: العفن البني في الفاكهة ذات النواة الحجرية'),
    ('peach', 'scab'): (['استخدم الري بالتنقيط حيثما أمكن لتجنب تبليل الأوراق.', 'قلّم الأشجار ووجّه نموها ليدخل الضوء ويمر الهواء بين الأغصان.'], 'جامعة كاليفورنيا: جرب اللوز والفاكهة ذات النواة الحجرية'),
    ('grape', 'leafroll disease'): (['استخدم شتلات عنب معتمدة خالية من الفيروسات عند إنشاء زراعة جديدة.', 'افحص الكرم بانتظام وتحقق من حالة الكروم المشتبه بها قبل إزالة ما تأكدت إصابته.', 'اسأل مرشدًا محليًا عن مراقبة البق الدقيقي والحشرات القشرية ومكافحتها.'], 'إرشاد جامعة ماساتشوستس: التفاف أوراق العنب'),
    ('strawberry', 'anthracnose'): (['افحص النباتات في الطقس الدافئ الرطب، حين يزداد احتمال انتشار الأنثراكنوز.', 'حسّن مرور الهواء وتجنب الإفراط في الري بالرش.'], 'إرشاد جامعة ولاية كارولاينا الشمالية: أنثراكنوز الفراولة'),
    ('raspberry', 'fire blight'): (['ابدأ بشتلات معتمدة خالية من الأمراض من مشتل موثوق.', 'أزل القصبات التي تأكدت إصابتها في طقس جاف وطهّر أدوات التقليم بين كل قطعتين.'], 'إرشاد جامعة ولاية ميشيغان: اللفحة النارية في توت العليق والتوت الأسود'),
    ('raspberry', 'gray mold'): (['قلّم القصبات وثبّتها على دعامات لفتح قلب النبات ومساعدته على الجفاف.', 'اقطف الثمار الناضجة بانتظام وتعامل معها برفق لتجنب الكدمات.'], 'جامعة كاليفورنيا: عفن البوتريتس في توت العليق وأقاربه'),
    ('blueberry', 'anthracnose'): (['قلّم الشجيرات واترك مسافات بينها لتقليل التزاحم وتجف بسرعة أكبر.', 'استخدم الري بالتنقيط حيثما أمكن حتى تبقى الشجيرات جافة.'], 'إرشاد جامعة ولاية كارولاينا الشمالية: أنثراكنوز ثمار التوت الأزرق'),
    ('blueberry', 'botrytis blight'): (['قلّم الشجيرات واترك مسافات بينها لتحسين التهوية.', 'تجنب الري بالرش والإفراط في التسميد النيتروجيني.'], 'جامعة كنتاكي: لفحة البوتريتس في التوت الأزرق'),
    ('blueberry', 'mummy berry'): (['ابحث بعد الحصاد عن الثمار المنكمشة تحت الشجيرات وبين الصفوف.', 'اجمع الثمار المتحجرة المتساقطة وأزلها قبل موسم النمو المقبل.', 'اختر أصنافًا مقاومة عند غرس الشجيرات أو استبدالها.'], 'إرشاد جامعة ولاية أوريغون: مرض تحجّر ثمار التوت الأزرق'),
    ('blueberry', 'rust'): (['قلّم الشجيرات وخفّف كثافتها لتحسين التهوية.', 'اختر أصنافًا مقاومة لصدأ أوراق التوت الأزرق عند إعادة الزراعة.'], 'جامعة كنتاكي: صدأ أوراق التوت الأزرق'),
    ('blueberry', 'scorch'): (['ازرع شتلات توت أزرق معتمدة خالية من الفيروسات.', 'افحص الشجيرات المشتبه بإصابتها قبل إزالتها. قد تكون الشجيرات القريبة مصابة حتى إن لم تظهر عليها أعراض.'], 'إرشاد جامعة ماساتشوستس: فيروس لفحة التوت الأزرق'),
    ('soybean', 'brown spot'): (['ناوب فول الصويا مع محصول غير عائل، مثل الذرة أو الحبوب الصغيرة، لتقليل بقاء المرض.', 'حيثما تسمح ممارسات حفظ التربة، اخلط بقايا المحصول المصابة بالتربة لتقليل بقاء المرض.'], 'شبكة حماية المحاصيل: التبقع البني في فول الصويا'),
    ('soybean', 'downy mildew'): (['اختر أصناف فول صويا مقاومة للبياض الزغبي.', 'ناوب فول الصويا مع محصول من خارج مجموعة الفاصوليا لمدة سنة واحدة على الأقل بعد الإصابة.'], 'إرشاد جامعة مينيسوتا: البياض الزغبي في فول الصويا'),
    ('soybean', 'mosaic'): (['ازرع بذور فول صويا عالية الجودة وخالية من الأمراض.', 'اختر صنفًا مقاومًا لفيروس موزاييك فول الصويا إن توفر.'], 'إرشاد جامعة ولاية كارولاينا الشمالية: فيروس موزاييك فول الصويا'),
    ('apple', 'rust'): (['اختر أصناف تفاح مقاومة للصدأ عند زراعة أشجار جديدة.', 'تجنب زراعة أصناف التفاح الحساسة قرب العرعر أو الأرز الأحمر الشرقي، فهذه النباتات قد تكون عوائل لفطريات الصدأ.'], 'إرشاد جامعة مينيسوتا: صدأ التفاح والأمراض المرتبطة به'),
    ('cherry', 'leaf spot'): (['اجمع أوراق الكرز المتساقطة لتقليل كمية الفطر التي تبقى للموسم المقبل.', 'إذا فقدت الشجرة معظم أوراقها مبكرًا بصورة متكررة، فاسأل مرشدًا محليًا عن خيارات الحماية.'], 'إرشاد جامعة مينيسوتا: تبقع أوراق الكرز'),
    ('grape', 'leaf spot'): (['قلّم النمو المتزاحم أو خفّف كثافته لتجف الأوراق بسرعة أكبر.', 'كافح الحشائش حول الكروم لتحسين مرور الهواء.'], 'جامعة كنتاكي: تبقعات أوراق العنب'),
    ('raspberry', 'leaf spot'): (['حافظ على صفوف ضيقة وخفّف كثافة النباتات المتزاحمة لتحسين التهوية.', 'أزل القصبات التي انتهت من الإثمار بعد الحصاد للحد من بقاء الفطر حتى الموسم المقبل.'], 'إرشاد جامعة مينيسوتا: تبقع أوراق توت العليق'),
    ('raspberry', 'yellow rust'): (['قلّم القصبات أو ثبّتها على دعامات وكافح الحشائش لتحسين مرور الهواء بين النباتات.', 'أزل القصبات التي انتهت من الإثمار بعد الحصاد وانقل بقايا النباتات بعيدًا عن الحقل.'], 'جامعة كاليفورنيا: الصدأ الأصفر في توت العليق الأحمر'),
    ('soybean', 'rust'): (['افحص الحقول بانتظام طوال موسم النمو بحثًا عن علامات الصدأ.', 'تابع التنبيهات المحلية عن المرض أو اسأل مرشدًا قبل أن تقرر إن كان النبات يحتاج إلى معالجة.'], 'إرشاد جامعة ولاية كارولاينا الشمالية: الصدأ الآسيوي لفول الصويا'),
    ('tomato', 'late blight'): (['تنتشر اللفحة المتأخرة سريعًا في الطقس البارد الرطب؛ افحص النباتات كثيرًا وأزل الأوراق المصابة.', 'اسقِ عند قاعدة النبات بالتنقيط أو بخرطوم نضّاح، بدلًا من الري فوق الأوراق.', 'تتوفر أصناف مقاومة للموسم المقبل، لكنها قد تظهر عليها أعراض في طقس ملائم جدًا للمرض.'], 'إرشاد جامعة مينيسوتا: اللفحة المتأخرة في الطماطم والبطاطس'),
    ('potato', 'late blight'): (['تنتشر اللفحة المتأخرة سريعًا في الطقس البارد الرطب؛ افحص الحقل بانتظام، وخصوصًا في الصباح الباكر.', 'أزل النباتات المصابة ونباتات البطاطس النابتة تلقائيًا وتخلّص منها بعيدًا عن الحقل.', 'اسأل مختصًا محليًا عن الوقاية في الوقت المناسب، فالتوقيت مهم.'], 'إرشاد جامعة مينيسوتا: اللفحة المتأخرة في الطماطم والبطاطس'),
    ('tomato', 'early blight'): (['يبقى الممرض في بقايا النباتات المصابة وفي التربة؛ أزل بقايا المحصول وناوب بعيدًا عن الطماطم والبطاطس لمدة سنتين على الأقل.', 'اسقِ عند قاعدة النبات بالتنقيط أو بخرطوم نضّاح، واترك مسافات أو استخدم أوتادًا لتحسين التهوية.', 'كافح الحشائش الباذنجانية والنباتات النابتة تلقائيًا، فقد تحمل المرض.'], 'إرشاد جامعة مينيسوتا: اللفحة المبكرة في الطماطم والبطاطس'),
    ('potato', 'early blight'): (['يبقى الممرض في بقايا النباتات المصابة وفي التربة؛ أزل بقايا المحصول وناوب بعيدًا عن الطماطم والبطاطس لمدة سنتين على الأقل.', 'اسقِ عند قاعدة النبات بالتنقيط أو بخرطوم نضّاح، واترك مسافات أو استخدم أوتادًا لتحسين التهوية.', 'كافح الحشائش الباذنجانية والنباتات النابتة تلقائيًا، فقد تحمل المرض.'], 'إرشاد جامعة مينيسوتا: اللفحة المبكرة في الطماطم والبطاطس'),
    ('apple', 'apple scab'): (['اجمع الأوراق المصابة المتساقطة وتخلّص منها لتقليل الأبواغ في الموسم التالي.', 'قلّم الأشجار واترك مسافات لتحسين مرور الهواء حتى تجف الأوراق أسرع.', 'تتوفر أصناف تفاح مقاومة للجرب عند إعادة الزراعة.'], 'شبكة الإرشاد الزراعي: جرب التفاح'),
    ('corn', 'gray leaf spot'): (['يبقى الممرض في بقايا المحصول؛ تساعد المناوبة والحراثة حيثما تناسب التربة على تقليل الأبواغ.', 'اختر هجينًا مقاومًا للزراعة المقبلة.'], 'إرشاد جامعة مينيسوتا: التبقع الرمادي لأوراق الذرة'),
    ('corn', 'common rust'): (['أفضل طريقة للحد من المرض هي زراعة هجين مقاوم.', 'افحص الحقول واسأل مختصًا عن الحاجة إلى المعالجة، فهي تعتمد على موعد ظهور الصدأ وشدته.'], 'إرشاد جامعة مينيسوتا: الصدأ الشائع في الذرة'),
    ('grape', 'black rot'): (['أزل حبات العنب المصابة والمتحجرة من الكروم ومن الأرض؛ فهذه الخطوة لها الأثر الأكبر.', 'قلّم المحاليق والقصبات المصابة خلال فترة السكون.', 'أزل أولى الأوراق المصابة عند ظهورها في الربيع.'], 'إرشاد جامعة ولاية أوهايو: العفن الأسود في العنب'),
    ('grape', 'downy mildew'): (['يبقى الممرض في الأوراق المتساقطة خلال الشتاء؛ أزل الأوراق المتراكمة.', 'يزيد المطر والري خطر التفشي؛ تجنب الري المتكرر بالرش وحافظ على تهوية الكروم.'], 'جامعة كاليفورنيا: البياض الزغبي في العنب'),
    ('peach', 'leaf curl'): (['عادةً ما يُحدّ من تجعد أوراق الخوخ بمعالجة في فترة السكون قبل انتفاخ البراعم، لا بعد ظهور الأعراض؛ وقد تتطلب السنوات الممطرة متابعة إضافية.', 'اسأل مختصًا محليًا عما يُسمح باستخدامه وعن التوقيت المناسب لمنطقتك.'], 'جامعة كاليفورنيا: تجعد أوراق الخوخ'),
    ('cherry', 'powdery mildew'): (['تعتمد المكافحة غالبًا على توقيت المعالجة في مراحل محددة من النمو، مثل أواخر السكون.', 'اسأل مختصًا محليًا عن المعالجة المعتمدة في منطقتك وتوقيتها.'], 'جامعة كاليفورنيا: البياض الدقيقي في الكرز'),
    ('strawberry', 'leaf scorch'): (['اترك مسافات لمرور الهواء وقلّل مدة ابتلال الأوراق؛ الري بالتنقيط أفضل من الرش.', 'أزل الأوراق القديمة وبقايا المحصول بعد الحصاد أو عند تجديد الزراعة.', 'قد تتوفر أصناف مقاومة.'], 'إرشاد جامعة ولاية كارولاينا الشمالية: لفحة أوراق الفراولة'),
    ('soybean', 'frog eye leaf spot'): (['يبقى الفطر في بقايا المحصول؛ يساعد خلط البقايا بالتربة على تحللها سريعًا وتقليل الأبواغ في الموسم المقبل.', 'افحص الحقل بانتظام؛ تعتمد جدوى المعالجة على شدة المرض.'], 'إرشاد جامعة نبراسكا: تبقع عين الضفدع واللفحة البكتيرية'),
    ('soybean', 'bacterial blight'): (['تبقى البكتيريا في بقايا المحصول؛ يساعد خلطها بالتربة وتدوير المحاصيل على الحد من بقائها.', 'استخدم أصنافًا مقاومة في الحقول التي سبق أن ظهرت فيها اللفحة البكتيرية.'], 'إرشاد جامعة نبراسكا: تبقع عين الضفدع واللفحة البكتيرية'),
}

CONSULT_AR = ("هذه معلومات عامة وليست توصية علاجية. استشر مهندسًا زراعيًا محليًا أو جهة الإرشاد الزراعي "
              "لتأكيد التشخيص وأي علاج قبل الرش. تختلف قواعد المبيدات والمنتجات المعتمدة من بلد إلى آخر.")


AR_ALIASES = {
    "cercospora leaf spot gray leaf spot": "gray leaf spot", "frogeye leaf spot": "frog eye leaf spot",
    "tomato yellow leaf curl virus": "yellow leaf curl virus", "tomato mosaic virus": "mosaic virus", "cedar apple rust": "rust",
}


def arabic_label_parts(label):
    crop, _, condition = (label or "").lower().partition("___")
    crop = crop.split("(", 1)[0].strip(" _")
    condition = re.sub(r"[^a-z0-9]+", " ", condition).strip()
    condition = AR_ALIASES.get(condition, condition)
    if crop == "blueberry" and condition == "botrytis":
        condition = "botrytis blight"
    return crop, condition


def arabic_advice_card(label):
    lookup_key = arabic_label_parts(label)
    english = advice_for(label)
    if english is None and lookup_key in AR_ADVICE:
        english = advice_for("___".join(lookup_key))
    html = f'<div class="adv" lang="ar" dir="rtl"><div class="adv-h"><span class="ic">{icon("leaf",18)}</span>ما يمكنك فعله</div>'
    if english and not english[2]:
        html += '<ul>' + ''.join(f'<li>{escape(x)}</li>' for x in HEALTHY_AR) + '</ul>'
    elif english and lookup_key in AR_ADVICE:
        bullets, title = AR_ADVICE[lookup_key]
        html += '<ul>' + ''.join(f'<li>{escape(x)}</li>' for x in bullets) + '</ul>'
        html += f'<div class="adv-src">المصدر: <a href="{escape(english[2], quote=True)}" target="_blank" rel="noopener noreferrer">{escape(title)}</a></div>'
    else:
        html += '<p>لا توجد نصائح موثقة بهذه اللغة لهذه الحالة حتى الآن.</p>'
    return html + f'<div class="consult">&#9888; {CONSULT_AR}</div></div>'


def icon(name, size=18):
    P = {
     "leaf": '<path d="M9 23c0-10 6-15 16-15 0 11-6 16-16 16m0 0 9-9"/>',
     "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
     "flask": '<path d="M9 3h6M10 3v6L4.5 19a2 2 0 0 0 1.8 3h11.4a2 2 0 0 0 1.8-3L14 9V3"/><path d="M7.5 15h9"/>',
     "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
     "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>',
    }
    vb = "0 0 32 32" if name == "leaf" else "0 0 24 24"
    return (f'<svg width="{size}" height="{size}" viewBox="{vb}" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-3px;flex-shrink:0">{P[name]}</svg>')

top = st.columns([6, 2, 2])
ar = top[1].toggle("العربية", value=False)
dark = top[2].toggle("داكن" if ar else "Dark", value=False)
L = T["ar" if ar else "en"]
def ui(en, ar_text):
    return ar_text if ar else en


def t(k, **kw):
    v = L.get(k) or T["en"].get(k, k)
    return v.replace("{mb}", str(kw.get("mb", 10)))

V = dict(paper="#0c1812", surface="#132a1e", ink="#ecfdf5", muted="#86efac", line="#22523b", tint="#1c3e2d") if dark else \
    dict(paper="#f4f8f5", surface="#ffffff", ink="#064e3b", muted="#4b6b5b", line="#bbf7d0", tint="#ecfdf5")
direction = "rtl" if ar else "ltr"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Readex+Pro:wght@400;500;600;700&display=swap');
:root{{--paper:{V['paper']};--surface:{V['surface']};--ink:{V['ink']};--muted:{V['muted']};--line:{V['line']};--tint:{V['tint']};--leaf:#16a34a;--leaf-deep:#15803d;}}
html,body,.stApp,[class*="css"],p,span,div,label{{font-family:"IBM Plex Sans Arabic","IBM Plex Sans",system-ui,sans-serif;}}
.stApp{{background:var(--paper);color:var(--ink);}}
.block-container{{max-width:920px;padding-top:1rem !important;padding-bottom:3rem;direction:{direction};}}
#MainMenu,footer,header[data-testid="stHeader"]{{visibility:hidden;height:0;}}
.stMarkdown,.stMarkdown p,label,[data-testid="stToggle"] p{{color:var(--ink);}}
.brandrow{{display:flex;align-items:center;gap:12px;border-bottom:1px solid var(--line);padding:6px 0 14px;margin-bottom:22px}}
.logo{{width:32px;height:32px;border-radius:8px;background:var(--leaf-deep);display:grid;place-items:center;color:#fff;font-size:1.1rem}}
.brand-name{{font-family:"Readex Pro",sans-serif;font-weight:700;font-size:1.25rem;color:var(--ink)}}
.brand-badge{{background:var(--tint);border:1px solid var(--line);color:var(--leaf-deep);font-weight:600;font-size:.72rem;padding:4px 10px;border-radius:999px}}
h1.hero{{font-family:"Readex Pro","IBM Plex Sans Arabic",sans-serif;font-weight:700;font-size:2.5rem;line-height:1.2;color:var(--ink);margin:8px 0 14px}}
p.lede{{font-size:1.05rem;line-height:1.7;color:var(--muted);max-width:640px}}
.pills{{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 26px}}
.pill{{background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:7px 14px;font-weight:600;font-size:.85rem;color:var(--ink)}}
.steps{{display:inline-flex;gap:26px;background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:8px 14px;margin-bottom:18px}}
.step{{display:flex;align-items:center;gap:8px;font-weight:600;font-size:.9rem;color:var(--muted)}}
.dot{{width:28px;height:28px;border-radius:50%;border:1.5px solid var(--line);display:grid;place-items:center;font-size:.8rem}}
.step.cur{{color:var(--ink)}} .step.cur .dot{{background:var(--leaf);border-color:var(--leaf);color:#fff}}
.dz-top{{text-align:center;margin-top:6px}}
.dz-icon{{color:var(--leaf-deep);width:68px;height:68px;border-radius:50%;background:var(--tint);display:grid;place-items:center;margin:0 auto 6px;font-size:1.9rem}}
.dz-title{{font-family:"Readex Pro","IBM Plex Sans Arabic",sans-serif;font-weight:700;font-size:1.35rem;color:var(--ink);margin:0}}
.dz-hint{{text-align:center;color:var(--muted);font-size:.85rem;margin:6px 0 10px}}
[data-testid="stFileUploaderDropzone"]{{align-items:center !important;justify-content:center !important;background:var(--surface);border:2px dashed var(--line);border-radius:18px;padding:22px;flex-direction:column;justify-content:center;gap:6px}}
[data-testid="stFileUploaderDropzoneInstructions"]{{display:none}}
[data-testid="stFileUploaderDropzone"] button{{font-size:0;background:linear-gradient(135deg,#16a34a,#15803d);border:none;border-radius:12px;padding:.8rem 2rem;box-shadow:0 4px 14px rgba(21,128,61,.3)}}
[data-testid="stFileUploaderDropzone"] button *{{display:none}}
[data-testid="stFileUploaderDropzone"] button::after{{content:"{t('btn_choose')}";font-size:1.05rem;font-weight:700;color:#fff}}
.stButton>button{{background:linear-gradient(135deg,#16a34a,#15803d);color:#fff;border:none;border-radius:12px;font-weight:700}}
.card{{background:var(--surface);border:1.5px solid var(--line);border-radius:18px;padding:16px 20px;box-shadow:0 4px 16px rgba(6,78,59,.08)}}
h3.sec{{font-family:"Readex Pro","IBM Plex Sans Arabic",sans-serif;font-weight:700;color:var(--ink);margin:30px 0 12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}}
.tip,.how{{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:14px 16px;font-size:.88rem;color:var(--muted)}}
.tip b,.how b{{display:block;color:var(--ink);font-size:.95rem;margin-bottom:3px}}
.num{{width:30px;height:30px;border-radius:50%;border:2px solid var(--leaf);display:grid;place-items:center;font-weight:700;color:var(--leaf);margin-bottom:8px}}
.res-title{{font-family:"Readex Pro",sans-serif;font-weight:700;font-size:1.5rem;color:var(--ink)}}
.bar{{height:10px;background:var(--tint);border-radius:999px;overflow:hidden;margin:4px 0 12px}}
.bar>div{{height:100%;background:linear-gradient(90deg,#22c55e,#15803d)}}
.warn,.demo{{background:#fef3c7;border:1.5px solid #f59e0b;color:#78350f;border-radius:12px;padding:10px 14px;font-weight:600;font-size:.88rem;margin-bottom:10px}}
.cls{{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}}
.chip{{background:var(--tint);border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:.8rem;color:var(--ink)}}
.chip.muted{{opacity:.7}}
.unsure{{background:#fee2e2;border:2px solid #dc2626;color:#991b1b;border-radius:14px;padding:14px 18px;font-weight:700;font-size:1rem;margin-bottom:10px}}
.prog{{background:var(--surface);border:1.5px solid var(--line);border-radius:18px;padding:18px 20px;box-shadow:0 4px 16px rgba(6,78,59,.08)}}
.prog-t{{display:flex;align-items:center;gap:10px;font-weight:700;font-size:1.05rem;color:var(--ink);margin-bottom:12px}}
.prog-t svg{{animation:pulse 1.2s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.25)}}}}
.prog-bar{{height:18px;background:var(--tint);border-radius:999px;overflow:hidden;border:1px solid var(--line)}}
.prog-bar>div{{height:100%;border-radius:999px;background:repeating-linear-gradient(45deg,#22c55e 0 12px,#16a34a 12px 24px);background-size:34px 34px;animation:stripes 1s linear infinite;transition:width .4s ease}}
@keyframes stripes{{to{{background-position:34px 0}}}}
.prog-s{{display:flex;justify-content:space-between;margin-top:8px;font-size:.8rem;color:var(--muted);font-weight:600}}
.prog-s .on{{color:var(--leaf-deep)}}
.prog-n{{margin-top:10px;font-size:.82rem;color:var(--muted)}}
.adv{{background:var(--surface);border:1.5px solid var(--line);border-left:6px solid var(--leaf);border-radius:18px;padding:18px 22px;box-shadow:0 4px 16px rgba(6,78,59,.08);margin-top:12px}}
.adv-h{{display:flex;align-items:center;gap:10px;font-family:"Readex Pro",sans-serif;font-weight:700;font-size:1.15rem;color:var(--leaf-deep);margin-bottom:10px}}
.adv-h span.ic{{width:34px;height:34px;border-radius:50%;background:var(--tint);display:grid;place-items:center}}
.adv ul{{list-style:none;margin:0 0 12px;padding:0}}
.adv li{{position:relative;padding:8px 0 8px 30px;border-bottom:1px solid var(--line);color:var(--ink);font-size:.95rem;line-height:1.5}}
.adv li:last-child{{border-bottom:none}}
.adv[dir="rtl"]{{border-left:1.5px solid var(--line);border-right:6px solid var(--leaf)}}
.adv[dir="rtl"] li{{padding:8px 30px 8px 0}}
.adv[dir="rtl"] li::before{{left:auto;right:0}}
.adv li::before{{content:"\\2713";position:absolute;left:0;top:8px;width:22px;height:22px;border-radius:50%;background:var(--leaf);color:#fff;font-size:.8rem;font-weight:700;display:grid;place-items:center}}
.adv-src{{display:inline-block;background:var(--tint);border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:.78rem;margin-bottom:10px}}
.adv-src a{{color:var(--leaf-deep);font-weight:600;text-decoration:none}}
.consult{{background:#fef3c7;border:1.5px solid #f59e0b;color:#78350f;border-radius:12px;padding:10px 14px;font-size:.85rem;font-weight:600;line-height:1.5}}
[class*="st-key-th_"] img{{border-radius:12px;transition:transform .18s ease,box-shadow .18s ease;cursor:pointer;border:2px solid var(--line)}}
[class*="st-key-th_"] img:hover{{transform:translateY(-3px) scale(1.04);box-shadow:0 8px 20px rgba(6,78,59,.25);border-color:var(--leaf)}}
.stButton>button:hover{{filter:brightness(1.08);transform:translateY(-1px)}}
[class*="st-key-s_"] button{{background:#334155;color:#fff;border:none}}
[class*="st-key-s_"] button p{{color:#fff}}
[class*="st-key-s_"] button:hover{{background:linear-gradient(135deg,#22c55e,#16a34a);color:#fff}}
.notes{{background:var(--surface);border:1.5px solid var(--line);border-radius:14px;padding:10px 16px;margin-bottom:12px;font-size:.88rem;color:var(--ink);font-weight:600;line-height:1.7}}
.st-key-cancel_photo button{{background:#fff;color:#b91c1c;border:2px solid #dc2626}}
.gc{{border:1.5px dashed var(--line);border-radius:12px;padding:12px;color:var(--muted);font-size:.85rem;margin-top:10px}}
</style>
""", unsafe_allow_html=True)

st.markdown(f'<div class="brandrow"><span class="logo">{icon("leaf",20)}</span><span class="brand-name">{t("app_name")}</span>'
            f'<span class="brand-badge">{t("hero_badge")}</span></div>'
            f'<h1 class="hero">{t("hero_title")}</h1><p class="lede">{t("hero_sub")}</p>'
            f'<div class="pills"><span class="pill">{icon("leaf")} {"١٢ محصولًا" if ar else "12 crops"}</span><span class="pill">{icon("bolt")} {ui("Instant AI Analysis", "تحليل فوري بالذكاء الاصطناعي")}</span>'
            f'<span class="pill">{icon("globe")} {ui("English &amp; العربية", "العربية والإنجليزية")}</span></div>',
            unsafe_allow_html=True)

import threading, time as _time
_RESULTS = {}   # sha256 of photo bytes -> raw API json (shared across sessions, in memory)

def _call_api_raw(data: bytes, name: str):
    import requests
    last = None
    for _ in range(8):
        try:
            r = requests.post(f"{API_URL}/api/predict", files={"file": (name, data)}, timeout=180)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            last = e; _time.sleep(15)
    raise last

def _progress_html(el):
    pct = min(95, 95 * (1 - 2.718 ** (-el / 22)))
    if el < 4: msg, cur = ui("Uploading your photo...", "جارٍ رفع الصورة…"), 0
    elif el < 25: msg, cur = ui("Analysing the leaf...", "جارٍ تحليل الورقة…"), 1
    else: msg, cur = ui("The model server was asleep and is waking up. This can take a few minutes. Please keep this page open.", "جارٍ تشغيل خادم النموذج. قد يستغرق ذلك بضع دقائق. يُرجى إبقاء الصفحة مفتوحة."), 1
    st_ = "".join(f'<span class="{"on" if i <= cur else ""}">{n}</span>' for i, n in enumerate(ui(["1. Upload", "2. Analyse", "3. Result"], ["١. رفع الصورة", "٢. التحليل", "٣. النتيجة"])))
    return (f'<div class="prog"><div class="prog-t">{icon("leaf",22)} {msg}</div>'
            f'<div class="prog-bar"><div style="width:{pct:.0f}%"></div></div>'
            f'<div class="prog-s">{st_}</div></div>')

def predict(data: bytes, name: str):
    if API_URL:
        key = hashlib.sha256(data).hexdigest()
        if key not in _RESULTS:
            box = {}
            def work():
                try: box["r"] = _call_api_raw(data, name)
                except Exception as e: box["e"] = e
            th = threading.Thread(target=work, daemon=True); th.start()
            ph = st.empty(); t0 = _time.time()
            while th.is_alive():
                ph.markdown(_progress_html(_time.time() - t0), unsafe_allow_html=True)
                _time.sleep(0.4)
            ph.empty()
            if "e" in box:
                raise box["e"]
            _RESULTS[key] = box["r"]
        raw = _RESULTS[key]
        preds = raw.get("predictions") or raw.get("top3") or raw.get("results")
        return [(p.get("label"), float(p.get("confidence", 0))) for p in preds[:3]], False
    h = int(hashlib.sha256(data).hexdigest(), 16)
    a = LABELS[h % 4]; rest = [l for l in LABELS if l != a]
    return [], True

steps_ph = st.empty()
dz_ph = st.empty()
st.session_state.setdefault("upk", 0)
photo = st.file_uploader(ui("photo", "صورة"), type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed", key=f"up_{st.session_state['upk']}")
if photo:
    # photo is loaded: hide the upload box; only a Cancel button is offered
    st.markdown('<style>[data-testid="stFileUploader"]{display:none}</style>', unsafe_allow_html=True)
else:
    dz_ph.markdown(f'<div class="dz-top"><div class="dz-icon">{icon("leaf",34)}</div><p class="dz-title">{t("dz_title")}</p></div>'
                   f'<p class="dz-hint">{t("dz_hint", mb=10)}</p>', unsafe_allow_html=True)

@st.dialog(ui("Remove this photo?", "هل تريد إزالة هذه الصورة؟"))
def confirm_remove(next_sample=None):
    st.write(ui("You are about to remove the photo you uploaded.", "أنت على وشك إزالة الصورة التي رفعتها.") + (ui(" The sample photo will be analysed instead.", " سيُحلّل التطبيق الصورة النموذجية بدلًا منها.") if next_sample else ui(" You can upload another one afterwards.", " يمكنك رفع صورة أخرى بعد ذلك.")))
    c_yes, c_no = st.columns(2)
    if c_yes.button(ui("Yes, remove it", "نعم، أزل الصورة"), use_container_width=True, key="dlg_yes"):
        st.session_state["upk"] += 1
        st.session_state.pop("sample", None)
        if next_sample:
            st.session_state["sample"] = next_sample
            st.session_state["scroll_up"] = True
        st.rerun()
    if c_no.button(ui("Keep it", "احتفظ بالصورة"), use_container_width=True, key="dlg_no"):
        st.rerun()

if photo:
    if st.button(ui("Cancel photo", "إلغاء الصورة"), key="cancel_photo", use_container_width=True):
        confirm_remove()
cur = 3 if (photo or st.session_state.get("sample")) else 1
steps = "".join(f'<span class="step {"cur" if i == cur else ""}"><span class="dot">{i}</span>{t(k)}</span>'
                for i, k in [(1, "step_photo"), (2, "step_analyse"), (3, "step_result")])
steps_ph.markdown(f'<div class="steps">{steps}</div>', unsafe_allow_html=True)

import base64
def load_sample(key):
    jpg = HERE / "samples" / f"{key}.jpg"
    if jpg.exists():
        return jpg.read_bytes()
    return base64.b64decode((HERE / "samples" / f"{key}.b64").read_text())
SAMPLES = json.loads((HERE / "samples" / "samples.json").read_text()) if (HERE / "samples" / "samples.json").exists() else {}
chosen = None
if photo:
    st.session_state.pop("sample", None)
elif st.session_state.get("sample") in SAMPLES:
    chosen = st.session_state["sample"]

st.markdown('<div id="result-anchor"></div>', unsafe_allow_html=True)
if photo or chosen:
    data = photo.getvalue() if photo else load_sample(chosen)
    c1, c2 = st.columns(2)
    c1.image(data, use_container_width=True)
    preds, demo = predict(data, photo.name if photo else chosen + ".jpg")
    with c2:
        if demo:
            st.markdown(f'<div class="demo">{ui("No model is connected to this draft, so no diagnosis is shown. Set API_URL to the FastAPI service to get real predictions.", "هذه النسخة غير متصلة بالنموذج، لذلك لا يمكن عرض تشخيص.")}</div>', unsafe_allow_html=True)
        else:
            if preds[0][1] < THRESHOLD:
                st.markdown(f'<div class="unsure">{ui("Not sure, please retake this photo: one leaf, natural light, plain background.", "النتيجة غير مؤكدة. أعد التصوير لورقة واحدة في ضوء طبيعي وعلى خلفية بسيطة.")}</div>', unsafe_allow_html=True)
            else:
                name = preds[0][0].replace("___", " - ").replace("_", " ")
                st.markdown(f'<div class="card"><div class="res-title">{name}</div></div>', unsafe_allow_html=True)
            if preds[0][1] >= THRESHOLD:
                if ar:
                    st.markdown(arabic_advice_card(preds[0][0]), unsafe_allow_html=True)
                else:
                    adv = advice_for(preds[0][0])
                    if adv:
                        bullets, src_name, src_url = adv
                        ah = f'<div class="adv"><div class="adv-h"><span class="ic">{icon("leaf",18)}</span>What you can do</div><ul>' + "".join(f"<li>{b}</li>" for b in bullets) + "</ul>"
                        if src_url:
                            ah += f'<div class="adv-src">Source: <a href="{src_url}" target="_blank">{src_name}</a></div>'
                        ah += f'<div class="consult">&#9888; {CONSULT}</div></div>'
                        st.markdown(ah, unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div class="adv"><div class="adv-h"><span class="ic">{icon("leaf",18)}</span>What you can do</div>No sourced advice is listed yet for this condition.<div class="consult" style="margin-top:10px">&#9888; {CONSULT}</div></div>', unsafe_allow_html=True)

st.markdown(f'<h3 class="sec">{icon("image",22)} {ui("Try a sample photo", "جرّب صورة نموذجية")}</h3>'
            f'<div class="notes"><div>&#9888; {ui("The model can make mistakes. Do not rely on a single result.", "قد يخطئ النموذج. لا تعتمد على نتيجة واحدة.")}</div>'
            f'<div>&#10003; {ui("Lab images are preferred: one leaf, natural light, plain background.", "لأفضل نتيجة، صوّر ورقة واحدة في ضوء طبيعي وعلى خلفية بسيطة.")}</div></div>', unsafe_allow_html=True)
cols = st.columns(6)
for i, (k, m) in enumerate(SAMPLES.items()):
    name = m["label"].replace("___", " - ").replace("_", " ").replace("(maize)", "").replace("  ", " ").strip()
    with cols[i % 6]:
        with st.container(key="th_" + k):
            st.image(load_sample(k), use_container_width=True)
        if st.button(name, key="s_" + k, use_container_width=True, help=("التصنيف المرجعي: " + name) if ar else "True label: " + m["label"].replace("___", " - ").replace("_", " ")):
            if photo:
                confirm_remove(k)
            else:
                st.session_state["sample"] = k
                st.session_state["scroll_up"] = True
                st.rerun()
if st.session_state.pop("scroll_up", False):
    try:
        import streamlit.components.v1 as components
        components.html("<script>const d=window.parent.document.getElementById('result-anchor');if(d){d.scrollIntoView({behavior:'smooth',block:'start'});}</script>", height=0)
    except Exception:
        pass  # scrolling is only a convenience

st.markdown(f'<h3 class="sec">{t("tips_title")}</h3><div class="grid">'
            + "".join(f'<div class="tip"><b>{t(a)}</b>{t(b)}</div>' for a, b in
                      [("tip_single_title", "tip_1"), ("tip_light_title", "tip_2"), ("tip_focus_title", "tip_3"), ("tip_bg_title", "tip_4")])
            + '</div>', unsafe_allow_html=True)
st.markdown(f'<h3 class="sec">{t("how_title")}</h3><div class="grid">'
            + "".join(f'<div class="how"><div class="num">{i}</div><b>{t(a)}</b>{t(b)}</div>' for i, (a, b) in
                      enumerate([("how_1_t", "how_1_d"), ("how_2_t", "how_2_d"), ("how_3_t", "how_3_d")], 1))
            + '</div>', unsafe_allow_html=True)

chips = "".join(f'<div style="margin-top:10px"><b>{c}</b><div class="cls">' + "".join(f'<span class="chip">{d}</span>' for d in ds) + '</div></div>' for c, ds in DIAGNOSED.items())
rec = "".join(f'<span class="chip muted">{c}</span>' for c in RECOGNIZED)
rec_block = f'<div style="margin-top:14px"><b>Crop recognized, no disease head</b><div class="cls">{rec}</div></div>' if RECOGNIZED else ""
st.markdown(f'<h3 class="sec">{ui("Supported classes", "الحالات المدعومة")}</h3><div class="card">{ui("The model covers 12 crops and 56 disease classes. Conditions per crop:", "يغطي النموذج ١٢ محصولًا و٥٦ حالة. الحالات حسب المحصول:")}'
            f'{chips}{rec_block}'
            f'<p style="color:var(--muted);font-size:.8rem;margin-top:12px">{ui("Source: class list of the deployed final model (12 crops, 12 disease heads, 56 classes). Weak classes with few training photos may show a low-confidence warning.", "المصدر: قائمة فئات النموذج النهائي المنشور (١٢ محصولًا و١٢ مصنفًا للأمراض و٥٦ حالة). قد يظهر تنبيه بانخفاض الثقة في الحالات التي لها صور تدريب قليلة.")}</p></div>', unsafe_allow_html=True)
