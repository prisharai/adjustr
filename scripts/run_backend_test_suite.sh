#!/bin/bash

# Backend Testing Script
# This script helps you test your backend code

BASE_URL="http://localhost:8000"

echo "=========================================="
echo "AdjustR Backend Testing"
echo "=========================================="
echo ""

# Check if backend is running
echo "🔍 Checking if backend is running..."
if curl -s -f "$BASE_URL/health" > /dev/null 2>&1; then
    echo "✅ Backend is running at $BASE_URL"
else
    echo "❌ Backend is not running!"
    echo ""
    echo "Please start the backend first:"
    echo "  Option 1: docker-compose up"
    echo "  Option 2: cd backend && uvicorn app.main:app --reload"
    echo ""
    exit 1
fi

echo ""
echo "Available test scripts:"
echo "  1. test_upload.py          - Test upload endpoints"
echo "  2. test_results_api.py      - Test results API with filtering"
echo "  3. test_damage_detection.py  - Test ML damage detection"
echo "  4. test_analysis_pipeline.py - Test complete analysis workflow"
echo "  5. test_video_processing.py  - Test video processing"
echo ""

# Get test selection
if [ -z "$1" ]; then
    echo "Usage: ./scripts/run_backend_test_suite.sh [test_name|all]"
    echo ""
    echo "Examples:"
    echo "  ./scripts/run_backend_test_suite.sh all              # Run all tests"
    echo "  ./scripts/run_backend_test_suite.sh test_upload      # Run upload tests only"
    echo "  ./scripts/run_backend_test_suite.sh test_results_api # Run results API tests"
    echo ""
    exit 0
fi

TEST_NAME=$1

# Run tests
case $TEST_NAME in
    all)
        echo "🚀 Running all tests..."
        echo ""
        python test_upload.py
        echo ""
        python test_results_api.py
        echo ""
        python test_damage_detection.py
        echo ""
        python test_analysis_pipeline.py
        echo ""
        python test_video_processing.py
        ;;
    upload|test_upload)
        echo "🚀 Running upload tests..."
        python test_upload.py
        ;;
    results|test_results_api)
        echo "🚀 Running results API tests..."
        python test_results_api.py
        ;;
    damage|test_damage_detection)
        echo "🚀 Running damage detection tests..."
        python test_damage_detection.py
        ;;
    pipeline|test_analysis_pipeline)
        echo "🚀 Running analysis pipeline tests..."
        python test_analysis_pipeline.py
        ;;
    video|test_video_processing)
        echo "🚀 Running video processing tests..."
        python test_video_processing.py
        ;;
    *)
        echo "❌ Unknown test: $TEST_NAME"
        echo "Available tests: all, upload, results, damage, pipeline, video"
        exit 1
        ;;
esac

echo ""
echo "=========================================="
echo "Testing complete!"
echo "=========================================="
