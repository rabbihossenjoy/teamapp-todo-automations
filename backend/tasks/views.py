from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import HttpResponse
from .models import Task
from .serializers import TaskSerializer
from .utils import generate_task_pdf, process_scan

class TaskViewSet(viewsets.ModelViewSet):
    # Default ordering for list view
    queryset = Task.objects.all().order_by('-created_at')
    serializer_class = TaskSerializer
    
    @action(detail=False, methods=['get'])
    def download_pdf(self, request):
        # Filter only incomplete tasks for the printable sheet
        tasks = Task.objects.filter(is_completed=False).order_by('created_at')
        
        pdf_buffer = generate_task_pdf(tasks)
        response = HttpResponse(pdf_buffer, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="todo_list.pdf"'
        return response

    @action(detail=False, methods=['post'])
    def scan_sheet(self, request):
        file = request.FILES.get('image')
        if not file:
            return Response({"error": "No image provided"}, status=status.HTTP_400_BAD_REQUEST)
        
        # We must use the exact same QuerySet as download_pdf to ensure alignment
        tasks = Task.objects.filter(is_completed=False).order_by('created_at')
        
        try:
            results = process_scan(file.read(), tasks)
            # Update tasks
            updated_count = 0
            for task_id, is_checked in results.items():
                if is_checked:
                    try:
                        t = Task.objects.get(id=task_id)
                        t.is_completed = True
                        t.save()
                        updated_count += 1
                    except Task.DoesNotExist:
                        continue
            
            return Response({"message": f"Processed. {updated_count} tasks marked as done.", "results": results})
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
