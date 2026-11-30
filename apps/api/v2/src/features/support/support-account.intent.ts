import { normalizeFaqQuestion } from './faq.repository.js';

export type AccountTopic =
  | 'ride'
  | 'wallet'
  | 'topup'
  | 'ledger'
  | 'payout'
  | 'profile'
  | 'vehicles'
  | 'partner'
  | 'places'
  | 'notifications'
  | 'support'
  | 'emergency';

const personal =
  /\b(my|mine|i have|i paid|did i|show me|mera|meri|mere|apna|apni|hamara|hamari|humara|humari)\b|मेर[ाेी]|अपन[ाेी]/u;
const instructions =
  /\b(how to|how do i|how can i|where do i|where can i|steps|kaise|kahan se)\b|कैसे|कहाँ से/u;
const transaction = /\b(transaction|transactions|ledger|activity)\b|लेन देन/u;
const ride =
  /\b(ride|rides|trip|trips|booking|bookings|receipt|fare|my driver|mera driver|meri gaadi|pickup point)\b|राइड|यात्रा|किराया|मेरा ड्राइवर/u;
const wallet =
  /\b(wallet|balance|earning|earnings|cash collected)\b|वॉलेट|बैलेंस|कमाई/u;
const topup = /\b(top ?ups?|add money|recharge)\b|टॉप अप|रिचार्ज/u;
const payout = /\b(payouts?|settlement|withdrawal)\b|पेआउट|भुगतान चक्र/u;
const readOnlyIntent =
  /\b(status|balance|amount|last|previous|recent|latest|current|upcoming|pending|completed|how much|kitna|kitni|kitne|kaunsi|kaunsa|dikhao|batao|show)\b|कितन|पिछल|आखिरी|स्थिति/u;

export function accountIntent(text: string, hasRideContext: boolean) {
  const query = normalizeFaqQuestion(text);
  const ownership = personal.test(query);
  const wantsInstructions = instructions.test(query);
  const topics = new Set<AccountTopic>();
  const followRide =
    hasRideContext &&
    /^(uska|uski|its|it|that|उसका|उसकी|उसमें)\b|^(उसका|उसकी|उसमें)|^(fare|receipt|payment status|kitna)( |$)/u.test(
      query,
    );
  const rideStatus =
    /\b(previous|last|latest|recent|current|active|ongoing|completed|status|kaunsi|kaunsa|pichli|pichla|aakhri)\b|पिछल|आखिरी|चालू|पूरी/u;
  const readTopic = ownership || readOnlyIntent.test(query);
  if (
    !wantsInstructions &&
    ((ride.test(query) && (ownership || rideStatus.test(query))) || followRide)
  )
    topics.add('ride');
  if (
    !wantsInstructions &&
    wallet.test(query) &&
    (readTopic || query === 'wallet')
  )
    topics.add('wallet');
  if (
    !wantsInstructions &&
    topup.test(query) &&
    (readTopic || /failed|fail|success|cancel/u.test(query))
  )
    topics.add('topup');
  if (
    !wantsInstructions &&
    transaction.test(query) &&
    (readTopic || wallet.test(query))
  )
    topics.add('ledger');
  if (
    !wantsInstructions &&
    payout.test(query) &&
    (readTopic || /setup|schedule|method/u.test(query))
  )
    topics.add('payout');
  if (!wantsInstructions && readTopic) {
    if (/\b(profile|account|role)\b|प्रोफाइल|खाता/u.test(query) && !topics.size)
      topics.add('profile');
    if (
      /\b(vehicles?|documents?|verification|car|bike)\b|वाहन|दस्तावेज़|वेरीफिकेशन/u.test(
        query,
      ) &&
      !topics.has('ride')
    )
      topics.add('vehicles');
    if (
      /\b(partner|application|onboarding|exit|dues|activation)\b|आवेदन|पार्टनर/u.test(
        query,
      )
    )
      topics.add('partner');
    if (/\b(saved places?|favourites?|favorites?)\b|सेव किए|सहेजे/u.test(query))
      topics.add('places');
    if (/\b(notifications?|alerts?)\b|नोटिफिकेशन|सूचना/u.test(query))
      topics.add('notifications');
    if (/\b(support (case|ticket)|complaint|ticket)\b|शिकायत|टिकट/u.test(query))
      topics.add('support');
    if (/\b(emergency contacts?)\b|आपातकालीन संपर्क/u.test(query))
      topics.add('emergency');
  }
  return {
    topics: [...topics].slice(0, 4),
    followRide,
    rideId:
      /(?:ride|trip|booking)\s*(?:id|#|ref(?:erence)?)\s*[:#]?\s*([\da-f-]{8,80})\b/iu.exec(
        text,
      )?.[1] ?? null,
    rideMode:
      /\b(current|active|ongoing|live|abhi|my driver|mera driver|meri gaadi)\b|चालू|अभी|मेरा ड्राइवर/u.test(
        query,
      )
        ? 'active'
        : /\b(completed|finished|complete)\b|पूरी/u.test(query)
          ? 'completed'
          : /\b(previous|last|pichli|pichla|aakhri)\b|पिछल|आखिरी/u.test(query)
            ? 'previous'
            : 'latest',
    rideList: /\b(recent rides|my rides|my trips|list|history)\b|राइड्स/u.test(
      query,
    ),
    driver:
      /\b(driver (?:wallet|rides?|trips?|earnings?)|driving|earning|earnings|payouts?|cash collected|driven)\b|ड्राइवर वॉलेट|कमाई/u.test(
        query,
      ),
    rider: /\b(rider|passenger)\b|राइडर|यात्री/u.test(query),
    topupStatus: /\b(failed|fail)\b|असफल/u.test(query)
      ? 'FAILED'
      : /\b(cancelled|canceled)\b|रद्द/u.test(query)
        ? 'CANCELLED'
        : /\b(successful|success|captured)\b|सफल/u.test(query)
          ? 'CAPTURED'
          : /\b(pending|processing)\b|लंबित/u.test(query)
            ? 'PENDING'
            : null,
    privateQuestion:
      (ownership && !wantsInstructions) ||
      /\b(otp|password|bank details|card number|aadhaar|private notes)\b/u.test(
        query,
      ),
  };
}

export type AccountIntent = ReturnType<typeof accountIntent>;
