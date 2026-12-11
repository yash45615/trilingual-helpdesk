
import csv
import random
from pathlib import Path

OUTPUT = Path("data/synthetic_tickets.csv")
random.seed(42)

# Each category has realistic ticket examples.
EXAMPLES = {
    "hindi": {
        "billing": [
            ("गलत बिल बना है", "मेरे खाते में इस महीने गलत राशि का बिल आया है। कृपया जांचें।"),
            ("Payment कट गया", "मेरे बैंक से पैसे कट गए लेकिन बिल अभी भी unpaid दिख रहा है।"),
            ("रिफंड नहीं मिला", "रिफंड का वादा किया गया था लेकिन अभी तक पैसे वापस नहीं आए।"),
            ("Extra charge", "मेरे बिल में बिना जानकारी के अतिरिक्त शुल्क जोड़ा गया है।"),
        ],
        "technical": [
            (
            "ऐप बार बार बंद हो रहा है",
            "ऐप खोलते ही क्रैश हो जाता है और सेवा उपलब्ध नहीं रहती।"
            ),
            (
            "लॉगिन सर्वर में त्रुटि",
            "सही पासवर्ड डालने पर भी authentication server error दे रहा है।"
            ),
            (
            "वेबसाइट की गति की समस्या",
            "वेबसाइट के पेज खुलने में कई मिनट लगते हैं और dashboard requests timeout हो रही हैं।"
            ),
            (
            "फाइल अपलोड विफल",
            "डॉक्यूमेंट अपलोड करने पर server error आता है और फाइल server तक नहीं पहुंचती।"
            ),
        ],
        
        "security_incident": [
            ("मेरा अकाउंट हैक हो गया", "किसी अनजान व्यक्ति ने मेरे अकाउंट में प्रवेश किया है।"),
            ("Ransomware attack", "मेरे कंप्यूटर की फाइलें ransomware से लॉक हो गई हैं।"),
            ("अनजान लॉगिन", "मेरे खाते में अनजान जगह से लॉगिन हुआ है।"),
            ("डेटा चोरी", "मुझे शक है कि किसी ने मेरा निजी डेटा चुरा लिया है।"),
        ],
        "account": [
            (
            "पासवर्ड रीसेट करना है",
            "मैं अपना पासवर्ड भूल गया हूं और अकाउंट credentials reset करने का तरीका जानना चाहता हूं।"
            ),
            (
            "अकाउंट बंद करना है",
            "मैं अपना अकाउंट स्थायी रूप से बंद करना चाहता हूं और इसकी प्रक्रिया जानना चाहता हूं।"
            ),
            (
            "रजिस्टर्ड मोबाइल नंबर बदलना है",
            "मुझे अपने अकाउंट में दर्ज पुराने मोबाइल नंबर की जगह नया नंबर जोड़ना है।"
            ),
            (
            "प्रोफाइल की जानकारी बदलनी है",
            "मुझे अपने अकाउंट प्रोफाइल में दर्ज नाम और संपर्क जानकारी बदलनी है।"
            ),
        ],
        "other": [
            ("जानकारी चाहिए", "मुझे आपकी सेवा और उसकी सुविधाओं के बारे में जानकारी चाहिए।"),
            ("शिकायत", "मेरी पिछली शिकायत का अभी तक कोई जवाब नहीं मिला है।"),
            ("सुझाव", "आपकी सेवा को बेहतर बनाने के लिए एक सुझाव देना चाहता हूं।"),
            ("संपर्क जानकारी", "मुझे सहायता टीम से संपर्क करने का तरीका बताएं।"),
        ],
    },
    "hindi_roman": {
        "billing": [
            ("Galat bill bana hai", "Mere account me is mahine galat amount ka bill aaya hai."),
            ("Payment kat gaya", "Bank se paise kat gaye lekin bill abhi bhi unpaid dikh raha hai."),
            ("Refund nahi mila", "Refund ka promise kiya tha lekin paise abhi tak wapas nahi aaye."),
            ("Extra charge", "Mere bill me bina bataye extra charge add kiya gaya hai."),
        ],
        "technical": [
            (
            "App baar baar crash ho raha hai",
            "App open karte hi crash ho jata hai aur service available nahi rehti."
            ),
            (
            "Login server error",
            "Sahi password dalne ke baad bhi authentication server error de raha hai."
            ),
            (
            "Website performance issue",
            "Website ke pages khulne me kai minute lagte hain aur dashboard requests timeout ho rahi hain."
            ),
            (
            "File upload fail ho raha hai",
            "Document upload karne par server error aata hai aur file server tak nahi pahunchti."
            ),
        ],
        "security_incident": [
            ("Mera account hack ho gaya", "Kisi unknown person ne mere account me access le liya hai."),
            ("Ransomware attack", "Mere computer ki files ransomware se lock ho gayi hain."),
            ("Unknown login", "Mere account me unknown location se login hua hai."),
            ("Data chori", "Mujhe lagta hai kisi ne mera personal data chura liya hai."),
        ],
        "account": [
            (
            "Password reset karna hai",
            "Main password bhool gaya hoon aur account credentials reset karne ka tarika janna chahta hoon."
            ),
            (
            "Account band karna hai",
            "Main apna account permanently close karna chahta hoon aur iska process janna chahta hoon."
            ),
            (
            "Registered mobile number badalna hai",
            "Mujhe account me linked purane mobile number ki jagah naya number add karna hai."
            ),
            (
            "Profile details change karni hain",
            "Mujhe apne account profile me saved name aur contact information change karni hai."
            ),
        ],
        "other": [
            ("Jankari chahiye", "Mujhe aapki service aur features ke baare me jankari chahiye."),
            ("Complaint", "Meri previous complaint ka abhi tak koi reply nahi mila."),
            ("Suggestion", "Aapki service better banane ke liye ek suggestion dena chahta hoon."),
            ("Contact details", "Mujhe support team se contact karne ka tarika bataiye."),
        ],
    },
    "bangla": {
        "billing": [
            ("ভুল বিল এসেছে", "এই মাসে আমার অ্যাকাউন্টে ভুল বিল এসেছে। দয়া করে পরীক্ষা করুন।"),
            ("পেমেন্ট কাটা হয়েছে", "ব্যাংক থেকে টাকা কাটা হয়েছে কিন্তু বিল এখনও বকেয়া দেখাচ্ছে।"),
            ("রিফান্ড পাইনি", "রিফান্ড দেওয়ার কথা ছিল কিন্তু এখনও টাকা ফেরত পাইনি।"),
            ("অতিরিক্ত চার্জ", "আমার বিলে না জানিয়ে অতিরিক্ত চার্জ যোগ করা হয়েছে।"),
        ],
        "technical": [
            (
            "অ্যাপ বারবার বন্ধ হয়ে যাচ্ছে",
            "অ্যাপ খুললেই ক্র্যাশ করছে এবং পরিষেবা ব্যবহার করা যাচ্ছে না।"
            ),
            (
            "লগইন সার্ভারে ত্রুটি",
            "সঠিক পাসওয়ার্ড দেওয়ার পরেও authentication server error দেখাচ্ছে।"
            ),
            (
            "ওয়েবসাইটের গতি সমস্যা",
            "ওয়েবসাইটের পেজ খুলতে কয়েক মিনিট লাগছে এবং dashboard requests timeout হচ্ছে।"
            ),
            (
            "ফাইল আপলোড ব্যর্থ",
            "ডকুমেন্ট আপলোড করলে server error আসছে এবং ফাইল server পর্যন্ত পৌঁছাচ্ছে না।"
            ),
        ],
        "security_incident": [
            ("আমার অ্যাকাউন্ট হ্যাক হয়েছে", "একজন অজানা ব্যক্তি আমার অ্যাকাউন্টে প্রবেশ করেছে।"),
            ("র‍্যানসমওয়্যার আক্রমণ", "আমার কম্পিউটারের ফাইল র‍্যানসমওয়্যারে লক হয়ে গেছে।"),
            ("অজানা লগইন", "আমার অ্যাকাউন্টে অজানা স্থান থেকে লগইন হয়েছে।"),
            ("তথ্য চুরি", "আমার ব্যক্তিগত তথ্য কেউ চুরি করেছে বলে সন্দেহ হচ্ছে।"),
        ],
        "account": [
            (
            "পাসওয়ার্ড রিসেট করতে চাই",
            "আমি পাসওয়ার্ড ভুলে গেছি এবং অ্যাকাউন্টের credentials reset করার পদ্ধতি জানতে চাই।"
            ),
            (
            "অ্যাকাউন্ট বন্ধ করতে চাই",
            "আমি স্থায়ীভাবে আমার অ্যাকাউন্ট বন্ধ করতে চাই এবং এর পদ্ধতি জানতে চাই।"
            ),
            (
            "নিবন্ধিত মোবাইল নম্বর পরিবর্তন",
            "আমার অ্যাকাউন্টে যুক্ত পুরোনো মোবাইল নম্বরের পরিবর্তে নতুন নম্বর যোগ করতে চাই।"
            ),
            (
            "প্রোফাইলের তথ্য পরিবর্তন",
            "আমার অ্যাকাউন্ট প্রোফাইলে সংরক্ষিত নাম এবং যোগাযোগের তথ্য পরিবর্তন করতে চাই।"
            ),
        ],
        "other": [
            ("তথ্য জানতে চাই", "আপনাদের পরিষেবা এবং সুবিধা সম্পর্কে জানতে চাই।"),
            ("অভিযোগ", "আমার আগের অভিযোগের এখনও কোনো উত্তর পাইনি।"),
            ("পরামর্শ", "আপনাদের পরিষেবা উন্নত করার জন্য একটি পরামর্শ দিতে চাই।"),
            ("যোগাযোগের তথ্য", "সাপোর্ট টিমের সঙ্গে যোগাযোগ করার উপায় বলুন।"),
        ],
    },
    "bangla_roman": {
        "billing": [
            ("Bhool bill esheche", "Ei mashe amar account e bhool bill esheche. Doya kore check korun."),
            ("Payment kete geche", "Bank theke taka keteche kintu bill ekhono due dekhacche."),
            ("Refund paini", "Refund dewar kotha chilo kintu ekhono taka ferot paini."),
            ("Extra charge", "Amar bill e na janiye extra charge add kora hoyeche."),
        ],
        "technical": [
            (
            "App bar bar bondho hoye jacche",
            "App khultei crash korche ebong service use kora jacche na."
            ),
            (
            "Login server error",
            "Thik password dewar poreo authentication server error dekhacche."
            ),
            (
            "Website performance problem",
            "Website er page khulte koyek minute lagche ebong dashboard requests timeout hocche."
            ),
            (
            "File upload fail",
            "Document upload korle server error asche ebong file server porjonto pouchacche na."
            ),
        ],
        "security_incident": [
            ("Amar account hack hoyeche", "Ekjon unknown person amar account e access niyeche."),
            ("Ransomware attack", "Amar computer er file ransomware diye lock hoye geche."),
            ("Unknown login", "Amar account e unknown location theke login hoyeche."),
            ("Data churi", "Mone hocche keu amar personal data churi koreche."),
        ],
        "account": [
            (
            "Password reset korte chai",
            "Ami password bhule gechi ebong account credentials reset korar process jante chai."
            ),
            (
            "Account bondho korte chai",
            "Ami permanently amar account close korte chai ebong er process jante chai."
            ),
            (
            "Registered mobile number change",
            "Amar account e linked purono mobile number er bodole notun number add korte chai."
            ),
            (
            "Profile information change",
            "Amar account profile e saved name ebong contact information change korte chai."
            ),
        ],
        "other": [
            ("Information chai", "Apnader service ebong features somporke jante chai."),
            ("Complaint", "Amar ager complaint er ekhono kono reply paini."),
            ("Suggestion", "Apnader service improve korar jonno ekta suggestion dite chai."),
            ("Contact details", "Support team er sathe contact korar upay bolun."),
        ],
    },
    "english": {
        "billing": [
            ("Incorrect invoice", "My account received an incorrect invoice this month. Please investigate."),
            ("Payment deducted", "The bank deducted my payment but the invoice still shows unpaid."),
            ("Refund missing", "My refund was promised but the money has not been returned."),
            ("Unexpected charge", "An additional charge appeared on my invoice without explanation."),
        ],
        "technical": [
            (
            "Application keeps crashing",
            "The application crashes every time I launch it and the service becomes unavailable."
            ),
            (
            "Login service error",
            "The authentication service returns a server error even when I enter the correct credentials."
            ),
            (
            "Website performance issue",
            "The website takes several minutes to load pages and dashboard requests frequently time out."
            ),
            (
            "File upload failure",
            "The document upload service returns an error and uploaded files never reach the server."
            ),
        ],

        "security_incident": [
            ("My account was hacked", "An unknown person has gained access to my account."),
            ("Ransomware attack", "My computer files have been locked by ransomware."),
            ("Unknown login detected", "I noticed a login to my account from an unknown location."),
            ("Suspected data theft", "I suspect someone has stolen my personal data."),
        ],
        "account": [
            (
            "Forgot password",
            "I forgot my password and need instructions to reset my account credentials."
            ),
            (
            "Close my account",
            "I want to permanently close my account and need information about the account closure process."
            ),
            (
            "Change registered phone number",
            "I need to replace the old phone number registered in my account with a new number."
            ),
            (
            "Update personal profile",
            "I need to change my personal name and contact details stored in my account profile."
            ),
        ],
        "other": [
            ("Need product information", "I would like to know more about your services and features."),
            ("Unresolved complaint", "I have not received a response to my previous complaint."),
            ("Service suggestion", "I would like to suggest an improvement to your service."),
            ("Support contact details", "Please tell me how to contact the support team."),
        ],
    },
}



CATEGORY_URGENCY = {
    "billing": [
        "low",       # Incorrect invoice
        "medium",    # Payment deducted, invoice unpaid
        "medium",    # Refund missing
        "high",      # Unexpected additional charge
    ],
    "technical": [
        "high",      # Application unavailable
        "medium",    # Login service error
        "high",      # Website performance severely affected
        "medium",    # File upload failure
    ],
    "security_incident": [
        "urgent",
        "urgent",
        "urgent",
        "urgent",
    ],
    "account": [
        "low",       # Password reset request
        "low",       # Account closure request
        "low",       # Registered number change
        "low",       # Profile information change
    ],
    "other": [
        "low",       # Information request
        "medium",    # Unresolved complaint
        "low",       # Suggestion
        "low",       # Contact information request
    ],
}

VARIATIONS = {
    "hindi": [
        "कृपया मेरी समस्या की जांच करें।",
        "मुझे इस समस्या का समाधान चाहिए।",
        "कृपया जल्द से जल्द मदद करें।",
        "मैंने दोबारा कोशिश की लेकिन समस्या बनी हुई है।",
        "इस वजह से मेरा काम रुक गया है।",
        "कृपया मुझे आगे का तरीका बताएं।",
    ],
    "hindi_roman": [
        "Kripya meri problem check karein.",
        "Mujhe is issue ka solution chahiye.",
        "Please jaldi help karein.",
        "Maine dobara try kiya lekin problem abhi bhi hai.",
        "Is wajah se mera kaam ruk gaya hai.",
        "Aage kya karna hai please batayein.",
    ],
    "bangla": [
        "দয়া করে আমার সমস্যাটি পরীক্ষা করুন।",
        "আমি এই সমস্যার সমাধান চাই।",
        "যত তাড়াতাড়ি সম্ভব সাহায্য করুন।",
        "আবার চেষ্টা করেছি কিন্তু সমস্যা এখনও রয়েছে।",
        "এই সমস্যার কারণে আমার কাজ বন্ধ হয়ে আছে।",
        "এরপর কী করতে হবে দয়া করে জানান।",
    ],
    "bangla_roman": [
        "Doya kore amar problem ta check korun.",
        "Ami ei problem er solution chai.",
        "Please taratari help korun.",
        "Abar try korechi kintu problem ekhono ache.",
        "Ei problem er jonno amar kaj bondho hoye ache.",
        "Ekhon ki korte hobe doya kore janan.",
    ],
    "english": [
        "Please investigate this issue.",
        "I need a solution to this problem.",
        "Could you help me as soon as possible?",
        "I tried again but the issue is still happening.",
        "This problem is preventing me from working.",
        "Please let me know what I should do next.",
    ],
}



def build_rows():
    rows = []
    ticket_id = 1

    language_groups = [
        ("hindi", "hindi", "devanagari", False, 100),
        ("hindi", "hindi_roman", "latin", True, 100),
        ("bangla", "bangla", "bengali", False, 100),
        ("bangla", "bangla_roman", "latin", True, 100),
        ("english", "english", "latin", False, 200),
    ]

    for language, example_key, script, romanized, count in language_groups:
        categories = list(EXAMPLES[example_key].keys())

        for index in range(count):
            category = categories[index % len(categories)]
            examples = EXAMPLES[example_key][category]

            example_index = (
                index // len(categories)
            ) % len(examples)

            subject, message = examples[example_index]

            urgency = CATEGORY_URGENCY[category][example_index]

            if category == "security_incident":
                urgency = "urgent"

            # Add a language-specific sentence to repeated examples.
            variation_index = (
                index // (len(categories) * len(examples))
            )

            if variation_index > 0:
                variations = VARIATIONS[example_key]
                variation = variations[
                    (variation_index - 1) % len(variations)
                ]
                message = f"{message} {variation}"

            rows.append({
                "ticket_id": f"TLG-{ticket_id:04d}",
                "language": language,
                "script": script,
                "is_romanized": romanized,
                "subject": subject,
                "message": message,
                "category": category,
                "urgency": urgency,
            })

            ticket_id += 1

    random.shuffle(rows)
    return rows

def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    rows = build_rows()

    with OUTPUT.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"Dataset created: {OUTPUT}")
    print(f"Total tickets: {len(rows)}")
    for language in ("hindi", "bangla", "english"):
        count = sum(row["language"] == language for row in rows)
        print(f"{language}: {count}")


if __name__ == "__main__":
    main()
