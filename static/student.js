let studentDirty = false;
let lastStudent = null;
const studentForm = document.querySelector('#student-form');
const studyList = document.querySelector('#student-studies');
const originalProfileIcon = document.querySelector('.profile-icon').cloneNode(true);
const degrees = ['Bachelor', 'Engineer', 'Master', 'Doctorate', 'Other'];

function studyDrafts() {
  return [...studyList.querySelectorAll('.study-card')].map(card => {
    const data = Object.fromEntries([...card.querySelectorAll('[data-field]')].map(input => [input.dataset.field, input.value]));
    if (card.dataset.id) data.id = Number(card.dataset.id);
    return data;
  });
}
function activeStudyIndex() {
  return [...studyList.querySelectorAll('.study-card')].findIndex(card => card.querySelector('[type=radio]').checked);
}
function renderStudyCards(studies, active) {
  studyList.replaceChildren();
  studies.forEach((study, index) => {
    const card = el('fieldset', undefined, 'study-card');
    if (study.id) card.dataset.id = study.id;
    card.append(el('legend', 'Programme ' + (index + 1)));
    const fields = el('div', undefined, 'student-fields');
    const addField = (label, key, value, options = null, type = 'text', required = false) => {
      const wrapper = el('label', label);
      const input = document.createElement(options ? 'select' : 'input');
      input.dataset.field = key;
      if (options) options.forEach(option => {
        const node = el('option', option); node.value = option; input.append(node);
      });
      else { input.type = type; input.maxLength = key === 'subjects' ? 500 : 120; }
      if (type === 'number') { input.min = '1'; input.max = '10'; }
      input.required = required; input.value = value ?? ''; wrapper.append(input); fields.append(wrapper);
    };
    addField('University','university',study.university,null,'text',true);
    addField('Major','major',study.major,null,'text',true);
    addField('Degree','degree',study.degree || 'Bachelor',degrees,'text',true);
    addField('Year of study','year',study.year || 1,null,'number',true);
    addField('Specialty (optional)','specialty',study.specialty);
    addField('Subjects (optional)','subjects',study.subjects);
    card.append(fields);
    const actions = el('div', undefined, 'study-card-actions');
    const activeLabel = el('label', undefined, 'check-label');
    const radio = document.createElement('input'); radio.type = 'radio'; radio.name = 'active-study'; radio.checked = index === active;
    activeLabel.append(radio, el('span','Active programme')); actions.append(activeLabel);
    const remove = el('button','Remove programme','link'); remove.type = 'button'; remove.disabled = studies.length === 1;
    remove.onclick = () => {
      const drafts = studyDrafts(), selected = activeStudyIndex(); drafts.splice(index, 1);
      studentDirty = true; renderStudyCards(drafts, selected === index ? 0 : selected > index ? selected - 1 : selected);
    };
    actions.append(remove); card.append(actions); studyList.append(card);
  });
  document.querySelector('#add-study').disabled = studies.length >= 12;
}
window.renderStudent = function(student) {
  if (!student) return;
  lastStudent = student;
  if (!studentDirty) {
    for (const key of ['first_name','last_name','email','bio','interests']) studentForm.elements[key].value = student[key] || '';
    renderStudyCards(student.studies, Math.max(0, student.studies.findIndex(s => s.id === student.active_study)));
  }
  const active = student.studies.find(s => s.id === student.active_study);
  const name = [student.first_name, student.last_name].filter(Boolean).join(' ');
  if (name) document.querySelector('#profile-mini').textContent = name;
  const avatar = document.querySelector('#student-avatar');
  const sidebar = document.querySelector('.profile-icon');
  if (student.has_photo) {
    const src = '/api/student/photo?v=' + student.photo_version;
    for (const target of [avatar, sidebar]) {
      const image = document.createElement('img'); image.src = src; image.alt = '';
      target.replaceChildren(image);
    }
  } else {
    avatar.textContent = ((student.first_name || 'S')[0] + (student.last_name || '')[0] || '').toUpperCase();
    sidebar.replaceChildren(...originalProfileIcon.cloneNode(true).childNodes);
  }
  document.querySelector('#remove-student-photo').disabled = !student.has_photo;
  document.querySelectorAll('.study-context-select').forEach(select => {
    select.replaceChildren();
    student.studies.forEach(s => {
      const option = rawEl('option', s.university + ' · ' + s.major); option.value = s.id; select.append(option);
    });
    select.value = String(active?.id ?? '');
  });
};
studentForm.addEventListener('input', () => { studentDirty = true; });
document.querySelector('#add-study').onclick = () => {
  const drafts = studyDrafts(), active = activeStudyIndex();
  drafts.push({degree:'Bachelor', year:1}); studentDirty = true; renderStudyCards(drafts, active);
};
studentForm.addEventListener('submit', async event => {
  event.preventDefault();
  const button = studentForm.querySelector('[type=submit]'); button.disabled = true;
  try {
    const data = Object.fromEntries(new FormData(studentForm));
    data.studies = studyDrafts(); data.active_index = activeStudyIndex();
    await api('student', data); studentDirty = false; await refresh(); notify('Profile saved.','success');
  } catch (error) { notify(error.message); }
  finally { button.disabled = false; }
});
document.querySelector('#student-photo-form').addEventListener('submit', async event => {
  event.preventDefault(); const form = event.currentTarget;
  try { await uploadMedia('student',1,Array.from(form.elements.photo.files)); form.reset(); await refresh(); notify('Photo saved.','success'); }
  catch (error) { notify(error.message); }
});
document.querySelector('#remove-student-photo').onclick = async () => {
  try { await removeResource('student/photo'); await refresh(); notify('Photo removed.'); }
  catch (error) { notify(error.message); }
};
document.querySelectorAll('.study-context-select').forEach(select => select.addEventListener('change', async () => {
  try { await api('student/active', {id:Number(select.value)}); await refresh(); notify('Active programme changed.'); }
  catch (error) { notify(error.message); if (lastStudent) window.renderStudent(lastStudent); }
}));
if (state?.student) window.renderStudent(state.student);
