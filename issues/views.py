import json

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import (
    VALID_STATUSES,
    CriticalIssue,
    Issue,
    LowPriorityIssue,
    Reporter,
)

ISSUES_FILE = settings.BASE_DIR / 'issues.json'
REPORTERS_FILE = settings.BASE_DIR / 'reporters.json'


# ---------- JSON file helpers ----------

def load_data(path):
    if not path.exists():
        return []
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read().strip()
        return json.loads(content) if content else []


def save_data(path, records):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(records, f, indent=2, ensure_ascii=False)


def parse_body(request):
    """Return (data, error_response). Body must be a JSON object."""
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse({'error': 'Invalid JSON body'}, status=400)
    if not isinstance(data, dict):
        return None, JsonResponse({'error': 'JSON body must be an object'}, status=400)
    return data, None


def parse_id(raw):
    """Return (int_id, error_response)."""
    try:
        return int(raw), None
    except (TypeError, ValueError):
        return None, JsonResponse({'error': 'id must be an integer'}, status=400)


def next_id(records):
    return max((r['id'] for r in records), default=0) + 1


# ---------- Reporter endpoints ----------

@csrf_exempt
def reporters(request):
    if request.method == 'POST':
        return create_reporter(request)
    if request.method == 'GET':
        return get_reporters(request)
    return JsonResponse({'error': 'Method not allowed'}, status=405)


def create_reporter(request):
    data, err = parse_body(request)
    if err:
        return err
    records = load_data(REPORTERS_FILE)
    reporter = Reporter(
        id=data.get('id', next_id(records)),
        name=data.get('name'),
        email=data.get('email'),
        team=data.get('team'),
    )
    try:
        reporter.validate()
    except ValueError as e:
        return JsonResponse({'error': str(e)}, status=400)
    if any(r['id'] == reporter.id for r in records):
        return JsonResponse({'error': 'Reporter ID already exists'}, status=400)
    records.append(reporter.to_dict())
    save_data(REPORTERS_FILE, records)
    return JsonResponse(reporter.to_dict(), status=201)


def get_reporters(request):
    records = load_data(REPORTERS_FILE)
    raw_id = request.GET.get('id')
    if raw_id is None:
        return JsonResponse(records, safe=False, status=200)
    reporter_id, err = parse_id(raw_id)
    if err:
        return err
    for record in records:
        if record['id'] == reporter_id:
            return JsonResponse(record, status=200)
    return JsonResponse({'error': 'Reporter not found'}, status=404)


# ---------- Issue endpoints ----------

@csrf_exempt
def issues(request):
    if request.method == 'POST':
        return create_issue(request)
    if request.method == 'GET':
        return get_issues(request)
    return JsonResponse({'error': 'Method not allowed'}, status=405)


def create_issue(request):
    data, err = parse_body(request)
    if err:
        return err
    records = load_data(ISSUES_FILE)
    fields = dict(
        id=data.get('id', next_id(records)),
        title=data.get('title'),
        description=data.get('description', ''),
        status=data.get('status', 'open'),
        priority=data.get('priority'),
        reporter_id=data.get('reporter_id'),
    )

    # Pick the subclass by priority (medium/high/invalid -> base Issue).
    if fields['priority'] == 'critical':
        issue = CriticalIssue(**fields)
    elif fields['priority'] == 'low':
        issue = LowPriorityIssue(**fields)
    else:
        issue = Issue(**fields)

    try:
        issue.validate()
    except ValueError as e:
        return JsonResponse({'error': str(e)}, status=400)

    if any(r['id'] == issue.id for r in records):
        return JsonResponse({'error': 'Issue ID already exists'}, status=400)
    if not any(r['id'] == issue.reporter_id for r in load_data(REPORTERS_FILE)):
        return JsonResponse({'error': 'Reporter not found'}, status=404)

    records.append(issue.to_dict())
    save_data(ISSUES_FILE, records)

    response_data = issue.to_dict()
    response_data['message'] = issue.describe()
    return JsonResponse(response_data, status=201)


def get_issues(request):
    records = load_data(ISSUES_FILE)

    raw_id = request.GET.get('id')
    if raw_id is not None:
        issue_id, err = parse_id(raw_id)
        if err:
            return err
        for record in records:
            if record['id'] == issue_id:
                return JsonResponse(record, status=200)
        return JsonResponse({'error': 'Issue not found'}, status=404)

    status = request.GET.get('status')
    if status is not None:
        if status not in VALID_STATUSES:
            return JsonResponse(
                {'error': f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}"},
                status=400)
        records = [r for r in records if r['status'] == status]

    return JsonResponse(records, safe=False, status=200)
