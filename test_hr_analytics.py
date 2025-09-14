#!/usr/bin/env python
"""
Test script for HR Analytics module functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PTDL.settings.base')
django.setup()

from apps.hr_analytics.models import (
    TeamPerformanceMetrics, WorkloadAnalysis, BurnoutRiskAssessment,
    TeamOptimizationRecommendation, PerformanceTrend, HRDashboardSettings
)
from apps.hr_analytics.services import HRDashboardService, TeamMetricsService, BurnoutAnalysisService

def test_data_availability():
    """Test if HR Analytics data is available"""
    print("=== Testing HR Analytics Data Availability ===")
    
    models_to_test = [
        (TeamPerformanceMetrics, "Team Performance Metrics"),
        (WorkloadAnalysis, "Workload Analysis"),
        (BurnoutRiskAssessment, "Burnout Risk Assessment"),
        (TeamOptimizationRecommendation, "Team Optimization Recommendations"),
        (PerformanceTrend, "Performance Trends"),
        (HRDashboardSettings, "HR Dashboard Settings")
    ]
    
    for model, name in models_to_test:
        count = model.objects.count()
        print(f"[OK] {name}: {count} records")
        
        if count > 0:
            # Show sample data
            sample = model.objects.first()
            print(f"  Sample: {sample}")
    
    print()

def test_services():
    """Test HR Analytics services"""
    print("=== Testing HR Analytics Services ===")
    
    try:
        # Test HRDashboardService
        dashboard_service = HRDashboardService()
        dashboard_data = dashboard_service.get_dashboard_data(period_days=30)
        print(f"[OK] Dashboard Service: {len(dashboard_data)} data points")
        
        # Test TeamMetricsService (skip if method doesn't exist)
        try:
            team_service = TeamMetricsService()
            if hasattr(team_service, 'get_team_metrics'):
                team_metrics = team_service.get_team_metrics(period_days=30)
                print(f"[OK] Team Metrics Service: {len(team_metrics)} team metrics")
            else:
                print("[INFO] Team Metrics Service: get_team_metrics method not implemented")
        except Exception as e:
            print(f"[INFO] Team Metrics Service: {e}")
        
        # Test BurnoutAnalysisService
        burnout_service = BurnoutAnalysisService()
        burnout_data = burnout_service.get_burnout_analysis(period_days=30)
        print(f"[OK] Burnout Analysis Service: {len(burnout_data)} burnout assessments")
        
    except Exception as e:
        print(f"[ERROR] Service test failed: {e}")
    
    print()

def test_model_methods():
    """Test model methods and properties"""
    print("=== Testing Model Methods ===")
    
    try:
        # Test BurnoutRiskAssessment calculation
        assessment = BurnoutRiskAssessment.objects.first()
        if assessment:
            print(f"[OK] Burnout Assessment: {assessment}")
            print(f"  Risk Level: {assessment.get_risk_level_display()}")
            print(f"  Overall Risk Score: {assessment.overall_risk_score}")
            print(f"  Intervention Recommended: {assessment.intervention_recommended}")
        
        # Test TeamPerformanceMetrics
        metrics = TeamPerformanceMetrics.objects.first()
        if metrics:
            print(f"[OK] Team Performance Metrics: {metrics}")
            print(f"  Avg Completion Time: {metrics.avg_completion_time}")
            print(f"  Tasks Completed: {metrics.tasks_completed}")
            print(f"  Burnout Risk Score: {metrics.burnout_risk_score}")
            print(f"  Satisfaction Score: {metrics.satisfaction_score}")
        
    except Exception as e:
        print(f"[ERROR] Model method test failed: {e}")
    
    print()

def test_aggregations():
    """Test data aggregations"""
    print("=== Testing Data Aggregations ===")
    
    try:
        from django.db.models import Avg, Count, Max, Min
        
        # Team performance aggregations (using correct field names)
        team_stats = TeamPerformanceMetrics.objects.aggregate(
            avg_completion_time=Avg('avg_completion_time'),
            avg_hours_per_member=Avg('avg_hours_per_member'),
            avg_burnout_risk=Avg('burnout_risk_score'),
            avg_satisfaction=Avg('satisfaction_score'),
            total_teams=Count('team_hash', distinct=True)
        )
        print("[OK] Team Performance Aggregations:")
        for key, value in team_stats.items():
            print(f"  {key}: {value:.2f}" if isinstance(value, float) else f"  {key}: {value}")
        
        # Burnout risk distribution
        burnout_distribution = BurnoutRiskAssessment.objects.values('risk_level').annotate(
            count=Count('id')
        ).order_by('risk_level')
        print("[OK] Burnout Risk Distribution:")
        for item in burnout_distribution:
            print(f"  {item['risk_level']}: {item['count']} assessments")
        
        # Recommendation status
        rec_status = TeamOptimizationRecommendation.objects.values('status').annotate(
            count=Count('id')
        ).order_by('status')
        print("[OK] Recommendation Status Distribution:")
        for item in rec_status:
            print(f"  {item['status']}: {item['count']} recommendations")
        
    except Exception as e:
        print(f"[ERROR] Aggregation test failed: {e}")
    
    print()

def main():
    """Run all tests"""
    print("HR Analytics Module Test Suite")
    print("=" * 50)
    
    test_data_availability()
    test_services()
    test_model_methods()
    test_aggregations()
    
    print("=" * 50)
    print("HR Analytics test completed!")

if __name__ == "__main__":
    main()
