# 📊 Marketing Analytics & Conversion Tracking Guide

## Overview
This guide provides the RiftBound marketing team with everything needed to monitor the health of the community and acquisition funnels. We use a combination of **PostHog** for product analytics, **GA4** for web attribution, and an **Internal Analytics Service** for unified reporting.

---

## 🚀 Key Performance Indicators (KPIs)

| Metric | What It Measures | Target (v1.0) |
|--------|------------------|---------------|
| **Conversion Rate** | % of landing page visitors who complete signup. | 15% |
| **Engagement Rate** | Avg. content clicks/votes per active user. | 3.5 |
| **Curation Index** | Ratio of community votes to content views. | 1:10 |
| **Retention (D7)** | % of users returning within 7 days. | 40% |

---

## 📈 Tracking Plan & Event Schema

All events are instrumented across the frontend and tracked in both PostHog and our internal database.

### 1. Acquisition Funnel
- **`page_view`**: Triggered when the landing page loads. Captures UTM parameters (`utm_source`, `utm_medium`, `utm_campaign`).
- **`onboarding_started`**: Triggered when a user clicks a primary CTA (e.g., "Join Discord", "Weekly Newsletter").
- **`signup_completed`**: Triggered when a user successfully submits their email for the newsletter.

### 2. Engagement & Curation
- **`content_click`**: Triggered when a user clicks an external content link (Blog, YouTube, etc.).
- **`content_vote`**: Triggered when a user upvotes/downvotes content.
- **`content_save`**: Triggered when a user saves a piece of content for later.
- **`creator_follow`**: Triggered when a user follows a specific creator profile.

### 3. Retention
- **`digest_opt_in`**: Triggered when a user subscribes to the daily/weekly digest.
- **`digest_click`**: Triggered when a user clicks a link from an email digest.

---

## 🛠️ Accessing Dashboards

### 1. PostHog (Product Funnels)
- **URL**: [https://app.posthog.com](https://app.posthog.com)
- **Primary Dashboard**: `RiftBound Hub v1.0`
- **Use Case**: Analyzing user behavior, conversion funnels, and retention trends.

### 2. Google Analytics 4 (Attribution)
- **URL**: [https://analytics.google.com](https://analytics.google.com)
- **Property**: `RiftBound Web (G-XXXXX)`
- **Use Case**: Measuring SEO performance, ad campaign attribution, and landing page bounce rates.

### 3. Internal Analytics API
- **Endpoint**: `/api/analytics/metrics/conversion-funnel`
- **Use Case**: Automated reporting for internal stakeholder updates.

---

## 📝 Adding New Events
To add new events to the tracking plan:
1. Update the **Internal Tracking Plan** document in Paperclip ([STA-8](/STA/issues/STA-8#document-plan)).
2. Request technical instrumentation from the Engineering team.
3. Once deployed, verify the event in the PostHog "Live Events" stream.

---

*Co-Authored-By: Paperclip <noreply@paperclip.ing>*
