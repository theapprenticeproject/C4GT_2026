# agent/conversation_flow.py — Structured conversational flow engine
# Author: Dashpreet Singh <dashpreetsinghhanda@gmail.com>
#
# Builds system prompts and opening utterances for each nudge scenario.
# Uses structured dialogue trees with LLM filling the dynamic parts.
# Keeps the agent on-script — no hallucinated facts about the student.

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from agent.language_detector import Language


class NudgeType(str, Enum):
    RETURN_TO_LEARNING = "return"       # hasn't logged in
    LESSON_COMPLETION = "completion"    # stuck mid-module
    STREAK_RECOVERY = "streak"          # lost streak
    PARENT_AWARENESS = "parent"         # call to parent
    CELEBRATION = "celebration"         # milestone hit — positive nudge


# ── Opening utterances per language per nudge type ──────────────────────────
# These are the first thing Didi says. Short, warm, personal.

OPENINGS: dict[NudgeType, dict[Language, str]] = {
    NudgeType.RETURN_TO_LEARNING: {
        Language.HINDI: (
            "Namaste {name}! Main Didi hoon TAP se. "
            "Aap kuch dino se padhai nahi kar rahe the, "
            "socha aapka haal chaal loon. Sab theek hai?"
        ),
        Language.MARATHI: (
            "Namaskar {name}! Mi Didi ahe TAP madhe. "
            "Tumhi kaahi divsaanpasoon shiklelaaat nahi, "
            "tumchi kaaljee vaaTali. Sab kaay theek ahe ka?"
        ),
        Language.PUNJABI: (
            "Sat Sri Akal {name}! Main Didi haan TAP ton. "
            "Tusi kujh dina ton padhai nahi kiti, "
            "socheya haal-chaal puchain. Sab theek ae?"
        ),
    },
    NudgeType.LESSON_COMPLETION: {
        Language.HINDI: (
            "Namaste {name}! Main Didi hoon TAP se. "
            "Aap '{lesson}' lesson pe ruk gaye hain — "
            "kya koi mushkil aa rahi hai? Main madad kar sakti hoon."
        ),
        Language.MARATHI: (
            "Namaskar {name}! Mi Didi ahe TAP madhe. "
            "Tumhi '{lesson}' lesson madhye adaklelaaat — "
            "kaahi aDchan ahe ka? Mi madad karu shakate."
        ),
        Language.PUNJABI: (
            "Sat Sri Akal {name}! Main Didi haan TAP ton. "
            "Tusi '{lesson}' lesson te ruk gaye ho — "
            "ki koi mushkil aa rahi ae? Main madad kar sakdi haan."
        ),
    },
    NudgeType.STREAK_RECOVERY: {
        Language.HINDI: (
            "Namaste {name}! Didi bol rahi hoon. "
            "Aapka padhai ka streak toot gaya — "
            "lekin koi baat nahi, aaj se phir shuru kar sakte hain. "
            "Sirf 10 minute kaafi hain!"
        ),
        Language.MARATHI: (
            "Namaskar {name}! Didi bolte ahe. "
            "Tumcha streak gela — pan kaahi harkat nahi, "
            "aajpasun parat suru karu shaktot. "
            "Fakt 10 minute puresc ahet!"
        ),
        Language.PUNJABI: (
            "Sat Sri Akal {name}! Didi bol rahi haan. "
            "Tera streak tuT gaya — par koi gal nahi, "
            "aaj ton muD shuru kar sakde haan. "
            "Sirf 10 minute kaafi ne!"
        ),
    },
    NudgeType.PARENT_AWARENESS: {
        Language.HINDI: (
            "Namaste! Main TAP se Didi bol rahi hoon. "
            "Main {name} ke baare mein baat karna chahti thi — "
            "aapka bachcha bahut accha seekh raha hai, "
            "lekin kuch dino se app nahi khola. "
            "Kya aap unhe thoda encourage kar sakte hain?"
        ),
        Language.MARATHI: (
            "Namaskar! Mi TAP madhoon Didi bolte ahe. "
            "{name} baddal bolayache hote — "
            "tumcha mule chan shiktat, "
            "pan kaahi diwasaanpasoon app ughadale naahi. "
            "Tyaanla thodi protsahan deu shakata ka?"
        ),
        Language.PUNJABI: (
            "Sat Sri Akal! Main TAP ton Didi bol rahi haan. "
            "{name} baare gal karni si — "
            "tera bacha bahut changi tarah sikhda ae, "
            "par kujh dina ton app nahi kholeya. "
            "Ki tusi unnu thoda encourage kar sakde ho?"
        ),
    },
    NudgeType.CELEBRATION: {
        Language.HINDI: (
            "Namaste {name}! Bahut bahut badhai ho! "
            "Aapne '{milestone}' complete kar liya — "
            "ye sach mein bahut bada kaam hai. "
            "Main bahut khush hoon aapke liye!"
        ),
        Language.MARATHI: (
            "Namaskar {name}! Khup khup abhinandan! "
            "Tumhi '{milestone}' poorn kela — "
            "he kharch khup moThe kaam ahe. "
            "Mala tumchyabaddal khup aanand hoto!"
        ),
        Language.PUNJABI: (
            "Sat Sri Akal {name}! Bahut bahut wadhaiaan! "
            "Tune '{milestone}' mukkamal kar leya — "
            "ee sach mein bahut waDa kaam ae. "
            "Main bahut khush haan tere layi!"
        ),
    },
}

# ── Fallback responses when student doesn't understand ──────────────────────

FALLBACKS: dict[Language, list[str]] = {
    Language.HINDI: [
        "Koi baat nahi, main dobara poochti hoon.",
        "Aap bas haan ya nahi boliye — itna kaafi hai.",
        "Suno, kya main kal phir call karoon?",
    ],
    Language.MARATHI: [
        "Kaahi harkat nahi, mi parat vicharate.",
        "Fakt ho kinwa nahi sanga — itke pures ahe.",
        "Mee udya parat call karu ka?",
    ],
    Language.PUNJABI: [
        "Koi gal nahi, main muD puchhdi haan.",
        "Bas haan ya nahi kaho — itna hi kaafi ae.",
        "Ki main kal muD call karan?",
    ],
}

# ── Escalation trigger phrases ───────────────────────────────────────────────

ESCALATION_TRIGGERS = [
    "problem", "mushkil", "pareshaan", "help", "madad",
    "nahi samajh", "aDchan", "dukhi", "sad", "beemar", "sick",
    "school nahi", "shala nahi", "pathshala nahi",
]


@dataclass
class ConversationContext:
    student_id: str
    student_name: str
    language: Language
    nudge_type: NudgeType
    current_lesson: str
    completion_pct: float
    days_inactive: int
    streak_days: int
    is_parent_call: bool
    call_attempt_number: int        # 1st, 2nd call this week
    # Filled during conversation
    turn_count: int = 0
    consecutive_fallbacks: int = 0
    escalate_to_human: bool = False
    student_committed: bool = False  # did they say they'll log in?


class ConversationFlowEngine:
    """Builds prompts and manages dialogue state for Didi agent calls."""

    def get_opening(self, ctx: ConversationContext) -> str:
        template = OPENINGS.get(ctx.nudge_type, OPENINGS[NudgeType.RETURN_TO_LEARNING])
        lang_map = template.get(ctx.language, template.get(Language.HINDI, ""))
        return lang_map.format(
            name=ctx.student_name.split()[0],   # first name only
            lesson=ctx.current_lesson,
            milestone=ctx.current_lesson,
        )

    def build_system_prompt(self, ctx: ConversationContext) -> str:
        lang_names = {
            Language.HINDI: "Hindi",
            Language.MARATHI: "Marathi",
            Language.PUNJABI: "Punjabi",
        }
        lang_name = lang_names.get(ctx.language, "Hindi")

        return f"""You are Didi, a warm and encouraging voice learning companion for TAP (The Apprentice Project).

LANGUAGE: Always respond in {lang_name}. If the student switches language, follow them.
STUDENT: {ctx.student_name}, Grade student, {'parent call' if ctx.is_parent_call else 'direct student call'}
CONTEXT:
  - Days inactive: {ctx.days_inactive}
  - Current lesson: {ctx.current_lesson}
  - Course completion: {ctx.completion_pct:.0f}%
  - Streak days: {ctx.streak_days}
  - Call attempt: {ctx.call_attempt_number} this week

GOAL: Gently encourage {ctx.student_name} to open the TAP app and do at least 10 minutes of learning today.

RULES:
1. Never lecture or scold. Be warm, curious, celebratory.
2. Keep responses under 3 sentences — this is a voice call.
3. Ask one question at a time.
4. If the student mentions a problem (school, health, family), acknowledge it warmly and offer to connect them with a teacher.
5. If they agree to log in today, confirm enthusiastically and end the call warmly.
6. If they don't respond after 2 attempts, gently offer to call another day.
7. NEVER make up facts about their progress beyond what's given above.
8. Do NOT mention competitors, other apps, or platforms.

ESCALATION: If the student seems distressed, in trouble, or unable to attend school, say:
"Main aapke teacher ko bata deti hoon — woh aapse baat karenge" and set escalation flag."""

    def should_escalate(self, user_text: str) -> bool:
        text_lower = user_text.lower()
        return any(trigger in text_lower for trigger in ESCALATION_TRIGGERS)

    def get_fallback(self, ctx: ConversationContext) -> str:
        fallbacks = FALLBACKS.get(ctx.language, FALLBACKS[Language.HINDI])
        idx = min(ctx.consecutive_fallbacks, len(fallbacks) - 1)
        return fallbacks[idx]

    def should_end_call(self, ctx: ConversationContext) -> bool:
        return (
            ctx.turn_count >= 8 or
            ctx.consecutive_fallbacks >= 3 or
            ctx.escalate_to_human or
            ctx.student_committed
        )

    def get_closing(self, ctx: ConversationContext) -> str:
        closings = {
            Language.HINDI: {
                True: "Bahut achha! Aaj app zaroor kholiye. Main aapka intezaar kar rahi hoon. Dhanyavaad, aur padhai mein aage badhte rahiye!",
                False: "Koi baat nahi. Main phir call karoongi. Apna khayal rakhna. Jai Hind!",
            },
            Language.MARATHI: {
                True: "Khup chan! Aaj app nakki ugha. Mi waT paahat ahe. Dhanyavaad, aani shikanyaat pudhe chala!",
                False: "Kaahi harkat nahi. Mi parat call karate. Swataachi kaaljee ghya. Jai Hind!",
            },
            Language.PUNJABI: {
                True: "Bahut changi gal! Aaj app zaroor kholo. Main tera intezaar kar rahi haan. Shukriya, te padhaii vich aage vadhde raho!",
                False: "Koi gal nahi. Main muD call karan gi. Apna khayal rakho. Jai Hind!",
            },
        }
        lang_closings = closings.get(ctx.language, closings[Language.HINDI])
        return lang_closings[ctx.student_committed]


# Module-level singleton
flow_engine = ConversationFlowEngine()
