(function () {
  'use strict';

  var statusColor = { queued: '#6c757d', running: '#007bff', completed: '#28a745', error: '#dc3545', interrupted: '#fd7e14' };
  var taskMessages = {};
  var lastSnapshot = '';

  function reportTasksFailure(error) {
    console.warn('[tasks] poll failed', error);
  }

  function taskHtml(task, isCurrent) {
    var color = statusColor[task.status] || '#6c757d';
    var icon = task.status === 'running' ? 'fa-spinner fa-pulse'
      : task.status === 'completed' ? 'fa-check-circle'
      : task.status === 'error' ? 'fa-times-circle'
      : task.status === 'queued' ? 'fa-clock'
      : 'fa-circle';
    var msgs = task.messages || [];
    taskMessages[task.id] = msgs;
    var lastMsg = msgs.length ? msgs[msgs.length - 1] : '(no messages)';
    var cls = isCurrent ? 'task-item p-2 border-bottom bg-current' : 'task-item p-2 border-bottom';
    var progress = msgs.length
      ? '<div class="progress mt-1" style="height:6px;"><div class="progress-bar progress-bar-striped progress-bar-animated" role="progressbar" style="width:' + (task.progress || 0) + '%;background:' + color + ';"></div></div>'
      : '';
    var logLink = msgs.length > 1
      ? '<div class="mt-1"><a href="#" onclick="toggleLog(event, \'' + task.id + '\')" class="text-sm">Show log (' + msgs.length + ' messages)</a></div>'
      : '';

    return '<div class="' + cls + '" data-task-id="' + task.id + '">' +
      '<div class="d-flex justify-content-between align-items-center">' +
        '<span><i class="fas ' + icon + '" style="color:' + color + ';width:18px;"></i> <strong>' + task.title + '</strong></span>' +
        '<span style="color:' + color + ';font-weight:600;">' + task.status + '</span>' +
      '</div>' +
      progress +
      '<div class="text-muted mt-1 text-sm">' + lastMsg + '</div>' +
      logLink +
      '<div class="task-log mt-1 d-none" id="task-log-' + task.id + '"></div>' +
    '</div>';
  }

  window.toggleLog = function (e, taskId) {
    e.preventDefault();
    var el = document.getElementById('task-log-' + taskId);
    if (el.classList.contains('d-none')) {
      el.classList.remove('d-none');
      el.textContent = (taskMessages[taskId] || []).join('\n');
    } else {
      el.classList.add('d-none');
    }
  };

  function pollTasks() {
    fetch(window.DEV_URLS.list_tasks)
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (resp) {
        var snap = JSON.stringify(resp);
        if (snap === lastSnapshot) return;
        lastSnapshot = snap;

        var count = document.getElementById('task-count');
        var depth = document.getElementById('queue-depth');
        var empty = document.getElementById('task-empty');
        var currentDiv = document.getElementById('current-task');
        var historyDiv = document.getElementById('history-tasks');

        var current = resp.current || null;
        var history = resp.history || [];

        count.textContent = (current ? 1 : 0) + history.length;

        if (resp.queue_depth > 0) {
          depth.classList.remove('d-none');
          depth.textContent = resp.queue_depth + ' pending';
        } else {
          depth.classList.add('d-none');
        }

        if (!current && !history.length) {
          empty.style.display = 'block';
          currentDiv.replaceChildren();
          historyDiv.replaceChildren();
          return;
        }
        empty.style.display = 'none';
        currentDiv.innerHTML = current ? taskHtml(current, true) : '';
        var h = '';
        history.forEach(function (t) { h += taskHtml(t, false); });
        historyDiv.innerHTML = h;
      })
      .catch(reportTasksFailure);
  }

  setInterval(pollTasks, 3000);
  pollTasks();
})();
