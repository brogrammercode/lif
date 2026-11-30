const guides = [
  [
    /book|fare|pickup|drop.off|destination|किराया|बुक/u,
    'Rider Home lets you choose pickup and drop-off. Review the actual route, vehicle options and fare in the booking flow before confirming.',
  ],
  [
    /ride|trip|receipt|cancel|qr|otp|राइड|यात्रा/u,
    'My Rides shows previous trips and their details. Active ride controls and the trip start code are in the active ride. Receipt availability and cancellation options depend on trip status.',
  ],
  [
    /pay|wallet|balance|top ?up|razorpay|वॉलेट|भुगतान/u,
    'My Wallet shows balance and transaction history. Use the wallet or ride payment screen for available methods. The payment status in 1More confirms whether a payment finished.',
  ],
  [
    /driver|payout|earning|cash|ड्राइवर|पेआउट/u,
    'Driver My Wallet shows earnings, ledger and payout cycle. Payout availability depends on the configured schedule and account status. Set up or review payout details from the wallet.',
  ],
  [
    /partner|document|vehicle|verification|onboard|पार्टनर|दस्तावेज़/u,
    'The Partner Program page shows current application status and available actions. Driver My Vehicles shows registrations and verification status. Add documents using the relevant official app form.',
  ],
  [
    /profile|account|phone|email|प्रोफाइल/u,
    'Profile settings contains Edit Profile and your current account options. Use the app settings to change your own account details.',
  ],
  [
    /place|favourite|favorite|स्थान/u,
    'Saved Places is where you can view and edit your saved locations. Pick the exact point on the map before saving.',
  ],
  [
    /help|support|complaint|notification|emergency|शिकायत|सहायता/u,
    'Help Me and Report a Complaint open a support conversation. Notifications shows updates. Emergency Contacts in Profile settings manages saved contacts.',
  ],
] as const;

export function supportPlatformContext(question: string) {
  const text = question.toLowerCase();
  return guides
    .filter(([topic]) => topic.test(text))
    .slice(0, 3)
    .map(([, guide]) => guide);
}
