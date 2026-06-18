# تدريب موديل نور — خطوة بخطوة

## متطلبات الجهاز
- GPU: RTX 3060 (6GB) أو أحسن ✅ Legion 5 Pro
- RAM: 16GB+
- مساحة: 20GB على الأقل

---

## الخطوة 1 — تثبيت المتطلبات

```bash
cd ai-service/transformer_training
pip install -r requirements_finetune.txt
```

---

## الخطوة 2 — تحميل الموديل
الموديل هيتحمل تلقائياً أول ما تشغّل السكريبت.

- **RTX 3060 (6GB)** → هيختار `Phi-3.5-mini-instruct` (3.8B)
- **RTX 3070/4060/4070 (8GB)** → هيختار `Qwen2.5-7B-Instruct` (7B)

---

## الخطوة 3 — تشغيل التدريب

```bash
python train_nour.py
```

**الوقت المتوقع:**
| GPU | الوقت |
|-----|-------|
| RTX 3060 6GB | ~3 ساعات |
| RTX 3070 8GB | ~2 ساعات |
| RTX 4070 8GB | ~1.5 ساعة |

---

## الخطوة 4 — النتيجة
بعد التدريب هتلاقي الموديل في:
```
ai-service/transformer_training/checkpoints/nour_model/
```

---

## الخطوة 5 — ربط الموديل بالـ AI Service
في `services/chat_service.py` غيّر من:
```python
# API mode
response = anthropic_client.messages.create(...)
```
إلى:
```python
# Local model mode
from transformer_training.inference import generate_response
response = generate_response(user_message, history)
```

---

## ملاحظات مهمة
- لو حصل `CUDA out of memory` → قلّل `MAX_SEQ` من 512 لـ 256
- لو الـ training بطيء جداً → قلّل `LORA_R` من 16 لـ 8
- الـ checkpoint الأفضل بيتحفظ تلقائياً بناءً على `eval_loss`
