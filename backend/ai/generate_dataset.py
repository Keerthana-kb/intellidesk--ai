
import csv
import os
import random
from collections import Counter

random.seed(42)

DATASET_PATH = os.path.join(
    os.path.dirname(__file__),
    "dataset",
    "it_support_tickets.csv"
)

TOTAL_RECORDS = 5000

# Category-specific IT support problems
ISSUES = {
    "Hardware": [
        "Laptop is not starting",
        "Desktop shuts down unexpectedly",
        "Keyboard keys are not responding",
        "Mouse is not working",
        "Laptop battery is not charging",
        "Monitor displays a black screen",
        "Laptop is overheating",
        "Hard drive is making unusual noises",
        "Computer restarts automatically",
        "USB ports are not detecting devices"
    ],
    "Software": [
        "Application crashes during startup",
        "Software installation fails",
        "Application freezes frequently",
        "Unable to update the application",
        "Software displays an unexpected error",
        "Application is running very slowly",
        "License activation is failing",
        "Application is not opening",
        "Software features are not working",
        "Compatibility issue after an update"
    ],
    "Network": [
        "Internet connection is unavailable",
        "Office Wi-Fi keeps disconnecting",
        "Network speed is extremely slow",
        "Unable to connect to VPN",
        "Internal server is unreachable",
        "Network connection drops frequently",
        "DNS resolution is failing",
        "Cannot access shared network folders",
        "Remote desktop connection fails",
        "Network authentication is unsuccessful"
    ],
    "Account Access": [
        "Unable to log in to the account",
        "Password reset is not working",
        "Account is locked",
        "Multi-factor authentication is failing",
        "User access permission is missing",
        "Unable to access company portal",
        "Login credentials are rejected",
        "New employee account is not activated",
        "Single sign-on is failing",
        "Account has been disabled unexpectedly"
    ],
    "Email": [
        "Unable to send emails",
        "Incoming emails are not received",
        "Email application is not opening",
        "Email attachments cannot be downloaded",
        "Mailbox storage is full",
        "Email synchronization is failing",
        "Emails are going to spam",
        "Shared mailbox access is unavailable",
        "Email notifications are not working",
        "Unable to configure email on mobile"
    ],
    "Security": [
        "Suspicious login activity detected",
        "Received a suspicious phishing email",
        "Antivirus is not updating",
        "Possible malware detected",
        "Unauthorized access attempt reported",
        "Multi-factor authentication alert received",
        "Unexpected security warning displayed",
        "Sensitive file access appears unauthorized",
        "Device security protection is disabled",
        "Possible data exposure reported"
    ],
    "Database": [
        "Database connection is failing",
        "Database query is running slowly",
        "Unable to access database records",
        "Database server is unavailable",
        "Database authentication failed",
        "Application cannot retrieve database data",
        "Database backup has failed",
        "Database transaction is getting stuck",
        "Database storage is almost full",
        "Unexpected database timeout occurred"
    ],
    "Printer": [
        "Printer is not responding",
        "Printer is showing an offline status",
        "Documents are stuck in the print queue",
        "Printer is producing blank pages",
        "Unable to connect to network printer",
        "Printer driver installation failed",
        "Print quality is very poor",
        "Printer is displaying an error",
        "Printer is not detecting paper",
        "Scanning functionality is not working"
    ]
}

ENVIRONMENTS = [
    "while working from the office",
    "while working remotely",
    "after restarting the device",
    "after a recent software update",
    "during normal business hours",
    "while accessing company resources",
    "during an important work task",
    "after changing network settings",
    "when multiple applications are running",
    "since the beginning of the workday"
]

IMPACTS = {
    1: [
        "Only one user is affected.",
        "The issue has a minor impact on daily work.",
        "A temporary workaround is available."
    ],
    2: [
        "A small team is affected.",
        "Some routine work is delayed.",
        "The user can continue with limited functionality."
    ],
    3: [
        "Multiple employees are affected.",
        "Important business activities are delayed.",
        "The issue is interrupting normal operations."
    ],
    4: [
        "A critical business service is unavailable.",
        "A large number of employees cannot work.",
        "Business operations are severely disrupted."
    ]
}

URGENCY = {
    1: [
        "There is no immediate deadline.",
        "The issue can be handled during routine support hours."
    ],
    2: [
        "The issue should be resolved soon.",
        "The user needs assistance within the working day."
    ],
    3: [
        "The issue needs urgent attention.",
        "The problem is affecting an important deadline."
    ],
    4: [
        "Immediate assistance is required.",
        "The issue needs emergency attention."
    ]
}

def get_priority(impact, urgency):
    score = (impact + urgency) / 2

    if score >= 3.5:
        return "Critical"
    elif score >= 2.5:
        return "High"
    elif score >= 1.5:
        return "Medium"
    else:
        return "Low"


def get_severity(impact):
    if impact == 4:
        return "Critical"
    elif impact == 3:
        return "High"
    elif impact == 2:
        return "Medium"
    return "Low"


def generate_ticket(ticket_id):
    category = random.choice(list(ISSUES.keys()))

    issue = random.choice(ISSUES[category])
    environment = random.choice(ENVIRONMENTS)

    impact = random.randint(1, 4)
    urgency = random.randint(1, 4)

    impact_text = random.choice(IMPACTS[impact])
    urgency_text = random.choice(URGENCY[urgency])

    description = (
        f"{issue}. {environment}. "
        f"{impact_text} {urgency_text}"
    )

    return {
        "ticket_id": ticket_id,
        "title": issue,
        "description": description,
        "category": category,
        "priority": get_priority(impact, urgency),
        "severity": get_severity(impact)
    }


def main():
    os.makedirs(os.path.dirname(DATASET_PATH), exist_ok=True)

    fieldnames = [
        "ticket_id",
        "title",
        "description",
        "category",
        "priority",
        "severity"
    ]

    tickets = [
        generate_ticket(i)
        for i in range(1, TOTAL_RECORDS + 1)
    ]

    with open(
        DATASET_PATH,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(tickets)

    print("\nDataset generated successfully!")
    print(f"File location: {DATASET_PATH}")
    print(f"Total records: {len(tickets)}")

    print("\nCategory distribution:")
    for category, count in Counter(
        ticket["category"] for ticket in tickets
    ).items():
        print(f"{category}: {count}")

    print("\nPriority distribution:")
    for priority, count in Counter(
        ticket["priority"] for ticket in tickets
    ).items():
        print(f"{priority}: {count}")


if __name__ == "__main__":
    main()
