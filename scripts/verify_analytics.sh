#!/bin/bash

# Verification script for RiftBound Analytics (STA-8)
# This script simulates a user funnel and verifies the metrics calculation.

API_BASE="http://localhost:8080/api/analytics"
USER_ID="test-user-$(date +%s)"
SESSION_ID="session-$(date +%s)"

echo "🚀 Starting Analytics Verification Funnel..."

# 1. Simulate Page View
echo "Step 1: Tracking Page View..."
curl -s -X POST "$API_BASE/events/page-view" \
  -H "Content-Type: application/json" \
  -d "{
    \"url\": \"https://riftbound.com/landing\",
    \"userId\": \"$USER_ID\",
    \"sessionId\": \"$SESSION_ID\",
    \"utmSource\": \"twitter\",
    \"utmMedium\": \"social\"
  }" | jq .

# 2. Simulate Onboarding Started (CTA Click)
echo -e "\nStep 2: Tracking Onboarding Started..."
curl -s -X POST "$API_BASE/events" \
  -H "Content-Type: application/json" \
  -d "{
    \"eventName\": \"ONBOARDING_STARTED\",
    \"userId\": \"$USER_ID\",
    \"sessionId\": \"$SESSION_ID\",
    \"properties\": {
      \"location\": \"hero\",
      \"text\": \"Weekly Newsletter\"
    }
  }" | jq .

# 3. Simulate Signup Completed
echo -e "\nStep 3: Tracking Signup Completed..."
curl -s -X POST "$API_BASE/events/signup-completed" \
  -H "Content-Type: application/json" \
  -d "{
    \"userId\": \"$USER_ID\",
    \"sessionId\": \"$SESSION_ID\",
    \"method\": \"email\"
  }" | jq .

# 4. Verify Conversion Funnel Metrics
echo -e "\n📊 Verifying Conversion Funnel Metrics..."
START_TIME=$(date -u -v-1H +"%Y-%m-%dT%H:%M:%SZ" 2>/dev/null || date -u -d '1 hour ago' +"%Y-%m-%dT%H:%M:%SZ")
END_TIME=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

curl -s -X GET "$API_BASE/metrics/conversion-funnel?start=$START_TIME&end=$END_TIME" | jq .

echo -e "\n✅ Verification Complete!"
