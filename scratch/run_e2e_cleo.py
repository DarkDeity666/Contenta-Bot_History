import os
import sys
import json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import story_director

SCRIPT = (
    "Cleopatra lived closer to the first Moon landing than to the building of the Great Pyramid. "
    "Here is how that can be true. "
    "The Great Pyramid at Giza was built for Pharaoh Khufu around 4,500 years ago. "
    "Cleopatra VII lived much later, ruling Egypt in the first century BCE. "
    "And Apollo 11 landed on the Moon in 1969. "
    "Count the years: more time separates Cleopatra from the pyramid builders than separates Cleopatra from the Moon landing. "
    "By the time she was queen, the pyramids had already stood for thousands of years. "
    "They were ancient monuments even to her. "
    "Cleopatra's world was also very different from the Egypt of the pyramid age. "
    "She lived during the rise of Rome, spoke Greek as part of the Ptolemaic ruling dynasty, and became Egypt's last active pharaoh. "
    "So when we picture Cleopatra beside the pyramids, remember: she wasn't living in the same era as the people who built them. "
    "To her, those giant monuments were already deep history."
)

res = story_director.render_script_direct(
    title="Cleopatra Lived Closer to the Moon Landing Than the Great Pyramid",
    full_narration=SCRIPT,
    voice_preset="kokoro_studio",
    script_id="e2e_cleopatra_v2",
    scale=1.0,
    concurrency=3,
)

print("E2E_RESULT:", json.dumps({k: v for k, v in res.items() if k != "plan"}, indent=2))
