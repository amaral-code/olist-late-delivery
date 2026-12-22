# Decisions and limits

**Late means a later calendar day.** The promised date has no time of day. An order delivered at 6 pm on the promised day is on time. Comparing timestamps would call it late.

**The customer is `customer_unique_id`.** `customer_id` is new for every order. Using it, nobody ever buys twice.

**One review per order.** 551 orders have more than one. The first answer is kept, because it is the one closest to the delivery.

**The main item describes the order.** Orders with several items take the category and the seller of the most expensive one. Value, freight and weight are sums.

**Distance is a straight line between zip prefixes.** Each prefix uses the median of its points, after dropping points outside Brazil. Real road distance is longer; what matters for the control is the order between routes.

**Controls are things known at the time of purchase.** Delivery days and shipping delay are not controls: they are part of the delay itself. Including them would erase the effect being measured.

**Errors are clustered by seller.** Two orders from the same seller share the same bad week. The bootstrap draws whole sellers for the same reason.

**Repeat purchase is counted only when 180 days could be observed.** Orders after February 2018 are left out, otherwise recent customers would look disloyal just because the data ends.

**The loss in R$ is a ceiling.** The central estimate (R$ 3,530) is not significant, so the summary quotes the bad end of the interval (R$ 7,682).

**Route dates use the 95th percentile of the last 120 days.** The newest 30 days are left out: at the start of a week only their fast orders have been delivered, and the date would be too short. Routes with fewer than 50 orders use the state, then the country. A test changes the future and checks that past dates stay the same.

**The survey explains part of the drop.** Late customers who answered after receiving gave 3.72, against 1.66 for those who answered before. Those are different people (the second group waited longer), so the difference is descriptive and is not called an effect.

## What did not work

- **Buying speed:** the gain in score is too small to defend in any state.
- **One rule for the whole country:** route dates in all states only bring the late rate from 7.0% to 6.2% and add 1.3 days on average. In São Paulo, Minas Gerais and Paraná, where most orders are, today's date is already as good or better. The gain is in the four states chosen.
- **Route dates during a crisis:** in November 2017 and December 2017 the rule was worse than Olist's own date (18% against 12% in November). A rule that looks at the past does not see Black Friday coming. Peak season needs a date set by a person.
