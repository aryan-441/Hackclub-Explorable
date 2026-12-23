const $ = (selector) => document.querySelector(selector);
const format = (value, digits = 0) => value.toLocaleString('en-GB', {
  minimumFractionDigits: digits,
  maximumFractionDigits: digits,
});
const settings = $('#settings');
const aircraft = $('#aircraft');
const flap = $('#flap');
const submit = $('.simulate');
const playButton = $('#play');
const timeline = $('#timeline');
const canvas = $('#plane');
const ctx = canvas.getContext('2d');
const sprites = {
  'A320-200': { down: 'a320', up: 'a320_without_landing_gear', x: 56, y: 41, scale: 1.55, flip: true },
  'B737-800': { down: 'b737_800', up: 'b737_800__without_landing_gear', x: 60, y: 42, scale: 1.55, flip: true },
  'B777-300ER': { down: 'b777_300er', up: 'b777_300er__without_landing_gear', x: 102, y: 56, scale: 1.13, flip: true },
  'C172 Skyhawk': { down: 'c172', x: 45, y: 43, scale: 1.25, flip: false },
  F35: { down: 'F35', up: 'F35_without_landing_gear', x: 62, y: 33, scale: 1.45, flip: true },
};
const images = new Map();
const startX = 138;
const endX = 1132;
const wheelY = 472;
const liftoffCue = 3.6;
const feetPerSecondPerKnot = 0.514444 / 0.3048;
const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
const lessonSteps = [
  {
    title: 'When do the wheels leave the runway?',
    instructions: [
      'Run the C172 with no wind. For the first replay, keep your eyes on the wheels. Which set comes up first?',
      'Drag the replay slider back until the phase reads Rotation. Look at the main wheels, under the cabin. Move the slider forward a little at a time until the phase reads Liftoff.',
      'Check the distance at liftoff and how much runway is left. We’ll use the same aircraft and runway in the next run.',
    ],
    label: 'Calm wind',
    runway: 4488,
    wind: 0,
  },
  {
    title: 'What changes with a tailwind?',
    instructions: [
      'Before you run it, pick one: will the C172 lift off earlier, later, or run out of runway? A 70 kt tailwind is deliberately extreme so the difference is easy to spot.',
      'Watch True airspeed and Ground speed as the C172 moves. At the end, subtract the smaller number from the larger one. How close is that to the wind setting?',
      'Go back to the lesson and compare this run with the first. Which run has the higher ground speed at the end? Which one actually lifts off?',
    ],
    label: '70 kt tailwind',
    runway: 4488,
    wind: -70,
  },
  {
    title: 'How much runway is enough?',
    instructions: [
      'Go back to calm wind, but leave the C172 only 850 ft. Look at where it lifted off in the first run and guess what will happen here.',
      'Run it and check the last frame. Did the nose come up before the aircraft reached the runway limit? Look for the shortfall just below the replay slider.',
      'In the sandbox, add that shortfall to the runway length and round up. Leave the other settings alone and try again. How much runway is left this time?',
    ],
    label: 'Short runway',
    runway: 850,
    wind: 0,
  },
];
const lessonRuns = new Map();
let lessonStep = 0;
let nextLessonRun;
let options = [];
let result;
let request;
let frame;
let elapsed = 0;
let lastTick;

function spriteImage(asset) {
  if (!images.has(asset)) {
    const image = new Image();
    image.addEventListener('load', () => {
      if (result?.samples) renderTime(elapsed);
      else drawPlane();
    });
    image.src = '/assets/aircraft/' + asset + '.png';
    images.set(asset, image);
  }
  return images.get(asset);
}

function drawPlane(distance = 0, pitch = 0, advance = 0, retracted = false) {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const sprite = sprites[aircraft.value];
  if (!sprite) return;
  const image = spriteImage(retracted && sprite.up ? sprite.up : sprite.down);
  if (!image.naturalWidth) return;
  const runway = result?.runway || settings.elements.runway.valueAsNumber || 4500;
  const x = startX + (endX - startX) * Math.max(0, Math.min(1, distance / runway));
  const forward = Math.min(advance * (endX - startX) / runway, canvas.width - x - 55);
  ctx.save();
  ctx.imageSmoothingEnabled = false;
  ctx.translate(Math.round(x + forward), Math.round(wheelY - forward * 0.38));
  ctx.rotate(-pitch);
  ctx.scale(sprite.flip ? -sprite.scale : sprite.scale, sprite.scale);
  ctx.drawImage(image, -sprite.x, -sprite.y);
  ctx.restore();
}

function setPhase(phase) {
  if ($('#phase').textContent !== phase) $('#phase').textContent = phase;
}

function showTelemetry(distance, airspeed, groundspeed) {
  for (const [id, value, unit] of [
    ['distance', distance, 'ft'], ['airspeed', airspeed, 'kt'], ['groundspeed', groundspeed, 'kt'],
  ]) {
    $('#' + id).replaceChildren(format(value) + ' ', Object.assign(document.createElement('small'), {
      textContent: unit,
    }));
  }
}

function sampleAt(samples, time) {
  let left = 0;
  let right = samples.length - 1;
  while (left < right) {
    const middle = Math.floor((left + right) / 2);
    if (samples[middle][0] < time) left = middle + 1;
    else right = middle;
  }
  const after = samples[left];
  if (!left || after[0] === time) return after;
  const before = samples[left - 1];
  const fraction = (time - before[0]) / (after[0] - before[0]);
  return after.map((value, index) => before[index] + (value - before[index]) * fraction);
}

function renderTime(position) {
  const time = Math.min(position, result.stopTime);
  const [, distance, airspeed, groundspeed] = sampleAt(result.samples, time);
  const rotating = result.rotationTime !== null && time >= result.rotationTime;
  const atEnd = time >= result.stopTime;
  const airborne = atEnd && result.liftoff;
  // use the last ground speed for the visual climb after the model ends
  const climbTime = airborne ? position - time : 0;
  const advance = groundspeed * feetPerSecondPerKnot * climbTime;
  const pitch = rotating ? Math.min(0.17, (time - result.rotationTime) * 0.092) : 0;

  let phase = rotating ? 'Rotation' : 'Ground roll';
  if (atEnd) {
    if (airborne) phase = 'Liftoff';
    else if (result.runwayEnd) phase = 'No liftoff';
    else phase = 'Takeoff failed';
  }
  setPhase(phase);
  showTelemetry(distance, airspeed, groundspeed);
  drawPlane(distance, pitch, advance, climbTime >= liftoffCue * 0.45);
  showOutcome(atEnd);
  $('#runway-fill').style.width = Math.min(100, 100 * distance / result.runway) + '%';
  timeline.value = result.stopTime ? Math.round(Number(timeline.max) * time / result.stopTime) : 0;
  const timeLabel = format(time, 1) + ' s';
  timeline.setAttribute('aria-valuetext', timeLabel + ', ' + phase);
  $('#clock').textContent = timeLabel;
}

function playbackEnd() {
  return result.stopTime + (result.liftoff ? liftoffCue : 0);
}

function pause() {
  if (frame !== undefined) cancelAnimationFrame(frame);
  frame = undefined;
  lastTick = undefined;
  playButton.textContent = result?.samples && elapsed >= playbackEnd() ? 'Replay' : 'Play';
}

function tick(now) {
  const playbackSpeed = Math.max(3, Math.min(5, result.stopTime / 5));
  if (lastTick !== undefined) elapsed = Math.min(playbackEnd(), elapsed + (now - lastTick) * playbackSpeed / 1000);
  lastTick = now;
  renderTime(elapsed);
  if (elapsed >= playbackEnd()) pause();
  else frame = requestAnimationFrame(tick);
}

function play() {
  if (elapsed >= playbackEnd()) elapsed = 0;
  playButton.textContent = 'Pause';
  frame = requestAnimationFrame(tick);
}

function updateRunwayLabels() {
  const runway = settings.elements.runway;
  $('#limit-label').textContent = runway.validity.valid
    ? 'Runway limit · ' + format(runway.valueAsNumber) + ' ft'
    : 'Runway limit';
  const wind = settings.elements.wind;
  const speed = wind.valueAsNumber;
  $('#replay-wind').textContent = !wind.validity.valid ? '' : speed === 0 ? 'Calm wind' :
    format(Math.abs(speed), 1).replace(/\.0$/, '') + ' kt ' + (speed < 0 ? 'tailwind' : 'headwind');
}

function clearRun() {
  request?.abort();
  request = undefined;
  result = undefined;
  pause();
  elapsed = 0;
  setPhase('Ready');
  showTelemetry(0, 0, 0);
  drawPlane(0);
  updateRunwayLabels();
  playButton.disabled = true;
  timeline.disabled = true;
  timeline.value = 0;
  timeline.removeAttribute('aria-valuetext');
  $('#clock').textContent = '0.0 s';
  $('#runway-fill').style.width = '0%';
  for (const id of ['rotation-mark', 'metrics', 'run-summary', 'charts', 'data', 'form-error', 'lesson-return']) {
    $('#' + id).hidden = true;
  }
  $('#outcome').textContent = 'Run a simulation to see results.';
  delete $('#outcome').dataset.state;
  submit.disabled = !options.length;
}

function displayLesson(focusHeading = false) {
  const step = lessonSteps[lessonStep];
  $('#lesson-counter').textContent = 'Step ' + (lessonStep + 1) + ' of ' + lessonSteps.length;
  $('#lesson-step').textContent = step.title;
  $('#lesson-instructions').replaceChildren(...step.instructions.map((instruction) => {
    const item = document.createElement('li');
    item.textContent = instruction;
    return item;
  }));
  const wind = step.wind ? Math.abs(step.wind) + ' kt tailwind' : 'Calm wind';
  $('#lesson-setup').textContent = 'C172 Skyhawk · ' + format(step.runway) + ' ft runway · ' + wind;
  $('#lesson-back').disabled = lessonStep === 0;
  $('#lesson-next').disabled = lessonStep === lessonSteps.length - 1;
  $('#lesson-run').disabled = !options.length;
  if (focusHeading) $('#lesson-step').focus();
}

function saveLessonRun(index, flight) {
  if (index === undefined || !flight.samples) return;
  lessonRuns.set(index, flight);
  const runs = [];
  lessonSteps.forEach(({ label }, index) => {
    const run = lessonRuns.get(index);
    if (!run) return;
    const [, distance, airspeed, groundSpeed] = run.samples.at(-1);
    const runSummary = document.createElement('div');
    const title = runSummary.appendChild(document.createElement('dt'));
    title.textContent = label;
    const summary = runSummary.appendChild(document.createElement('dd'));
    summary.textContent = (run.liftoff ? 'Liftoff' : 'No liftoff') +
      ' at ' + format(distance) + ' ft · ' + format(airspeed) + ' kt true airspeed · ' +
      format(groundSpeed) + ' kt ground speed';
    runs.push(runSummary);
  });
  $('#lesson-runs').replaceChildren(...runs);
  $('#lesson-comparison').hidden = false;
}

function selectAircraft() {
  const selected = options.find(({ name }) => name === aircraft.value);
  if (!selected) return;
  flap.replaceChildren(new Option('Automatic'), ...selected.flaps.map((value) => new Option(value)));
  settings.elements.mass.value = selected.mass;
  const sprite = sprites[selected.name];
  if (sprite) {
    spriteImage(sprite.down);
    if (sprite.up) spriteImage(sprite.up);
  }
}

function showMetric(id, value, unit, digits) {
  const metric = $('#' + id);
  if (value === null) {
    metric.textContent = '—';
    return;
  }
  metric.replaceChildren(format(value, digits) + ' ', Object.assign(document.createElement('small'), {
    textContent: unit,
  }));
}

function fillTable() {
  const rows = document.createDocumentFragment();
  for (const [time, distance, airspeed, groundspeed] of result.samples) {
    const row = rows.appendChild(document.createElement('tr'));
    for (const value of [time, airspeed, groundspeed, distance]) {
      row.insertCell().textContent = format(value, 2);
    }
  }
  $('#samples').replaceChildren(rows);
}

function showOutcome(atEnd) {
  const outcome = $('#outcome');
  let message;
  if (!atEnd) {
    message = 'Replay in progress.';
    delete outcome.dataset.state;
  } else {
    outcome.dataset.state = result.liftoff ? 'success' : 'warning';
    if (result.liftoff) {
      message = 'Liftoff achieved! ' + format(result.remaining, 2) + ' ft of runway left.';
    } else if (result.remaining !== null && result.remaining !== undefined) {
      const rotation = result.rotationTime === null
        ? ' The aircraft reached the runway end before rotation.'
        : ' The aircraft rotated but was still on the ground at the runway end.';
      message = 'Runway too short by ' + format(-result.remaining, 2) + ' ft.' + rotation;
    } else {
      message = (result.runwayEnd ? 'Runway limit reached. ' : '') + result.reason;
    }
  }
  if (outcome.textContent !== message) outcome.textContent = message;
}

function showResult() {
  if (!result.samples) {
    setPhase('Takeoff failed');
    showOutcome(true);
    return;
  }

  showMetric('rotation-speed', result.rotationSpeed, 'kt', 2);
  showMetric('ground-roll', result.groundRoll, 'ft', 2);
  showMetric('takeoff-time', result.takeoffTime, 's', 2);
  showMetric('air-density', result.airDensity, 'kg/m³', 3);
  $('#selected-flap').textContent =
    (flap.value === 'Automatic' ? 'Optimal flap setting: ' : 'Flap setting: ') + result.flap;
  $('#utilisation').textContent = result.groundRoll === null ? '' :
    'Runway utilisation: ' + format(100 * result.groundRoll / result.runway, 1) + '%';
  if (result.rotationTime !== null) {
    const [, distanceAtRotation] = sampleAt(result.samples, result.rotationTime);
    $('#rotation-mark').style.left = (100 * distanceAtRotation / result.runway) + '%';
    $('#rotation-mark').title = 'Rotation · ' + format(distanceAtRotation) + ' ft';
    $('#rotation-mark').hidden = false;
  }

  for (const id of ['metrics', 'run-summary', 'charts', 'data']) $('#' + id).hidden = false;
  drawCharts();
  if ($('#data').open) fillTable();
  timeline.disabled = result.stopTime === 0;
  playButton.disabled = playbackEnd() === 0;
  elapsed = motionPreference.matches ? playbackEnd() : 0;
  if (matchMedia('(max-width: 850px)').matches && $('.visualisation').getBoundingClientRect().top < 0) {
    $('.visualisation').scrollIntoView({ block: 'start' });
  }
  renderTime(elapsed);
  if (motionPreference.matches) pause();
  else if (playbackEnd()) play();
}

function drawChart(canvas, maximum, unit, series) {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;
  const density = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * density);
  canvas.height = Math.round(height * density);
  const context = canvas.getContext('2d');
  context.scale(density, density);
  const left = 49;
  const right = width - 16;
  const top = 18;
  const bottom = height - 27;
  const duration = result.stopTime || 1;
  const x = (time) => left + (right - left) * time / duration;
  const y = (value) => bottom - (bottom - top) * value / maximum;
  context.font = '10px ui-monospace, monospace';
  context.fillStyle = '#526664';

  for (let index = 0; index <= 4; index++) {
    const value = maximum * index / 4;
    const level = y(value);
    context.strokeStyle = '#d5ded8';
    context.beginPath();
    context.moveTo(left, level);
    context.lineTo(right, level);
    context.stroke();
    context.textAlign = 'right';
    context.fillText(format(value), left - 6, level + 3);
  }
  context.textAlign = 'left';
  context.fillText(unit, left, top - 6);
  context.fillText('0 s', left, bottom + 16);
  context.textAlign = 'right';
  context.fillText(format(result.stopTime, 1) + ' s', right, bottom + 16);

  for (const { values, colour, dashed } of series) {
    context.strokeStyle = colour;
    context.lineWidth = 1.75;
    context.setLineDash(dashed ? [5, 4] : []);
    context.beginPath();
    for (const [time, value] of values) context.lineTo(x(time), y(value));
    context.stroke();
  }
}

function drawCharts() {
  if (!result?.samples) return;
  const air = result.samples.map(([time, , speed]) => [time, speed]);
  const ground = result.samples.map(([time, , , speed]) => [time, speed]);
  const travelled = result.samples.map(([time, distance]) => [time, distance]);
  const maxSpeed = Math.max(20, ...air.map(([, speed]) => speed), ...ground.map(([, speed]) => speed));
  drawChart($('#speed-chart'), Math.ceil(maxSpeed / 20) * 20, 'kt', [
    { values: air, colour: '#126253' },
    { values: ground, colour: '#665898', dashed: true },
  ]);
  drawChart($('#distance-chart'), result.runway, 'ft', [
    { values: travelled, colour: '#126253' },
    { values: [[0, result.runway], [result.stopTime || 1, result.runway]], colour: '#9d3f25', dashed: true },
  ]);
}

for (const button of document.querySelectorAll('[data-theme]')) {
  button.addEventListener('click', () => {
    const theme = button.dataset.theme;
    for (const choice of document.querySelectorAll('[data-theme]')) {
      choice.setAttribute('aria-pressed', String(choice === button));
    }
    const scenery = $('#scenery');
    scenery.src = '/assets/Scenery/airport_' + theme + '.png';
    scenery.alt = (theme === 'day' ? 'Daytime' : 'Night-time') + ' airport with an air traffic control tower';
  });
}

settings.addEventListener('input', (event) => {
  if (event.target === aircraft) selectAircraft();
  clearRun();
});

settings.addEventListener('submit', async (event) => {
  event.preventDefault();
  const guidedRun = nextLessonRun;
  nextLessonRun = undefined;
  clearRun();
  $('#lesson-return').hidden = guidedRun === undefined;
  const inputs = Object.fromEntries(new FormData(settings));
  for (const name of ['mass', 'runway', 'elevation', 'temperature', 'wind']) inputs[name] = Number(inputs[name]);

  const controller = new AbortController();
  request = controller;
  submit.disabled = true;
  setPhase('Calculating');
  try {
    const response = await fetch('/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(inputs),
      signal: controller.signal,
    });
    const payload = await response.json();
    if (request !== controller) return;
    if (!response.ok) throw new Error(payload.error);
    result = payload;
    showResult();
    saveLessonRun(guidedRun, payload);
  } catch (error) {
    if (request !== controller) return;
    setPhase('Ready');
    $('#form-error').textContent = error.message || 'Simulation unavailable.';
    $('#form-error').hidden = false;
  } finally {
    if (request === controller) {
      request = undefined;
      submit.disabled = false;
    }
  }
});

$('#lesson-back').addEventListener('click', () => {
  lessonStep--;
  displayLesson(true);
});
$('#lesson-next').addEventListener('click', () => {
  lessonStep++;
  displayLesson(true);
});
$('#lesson-run').addEventListener('click', () => {
  const { runway, wind } = lessonSteps[lessonStep];
  aircraft.value = 'C172 Skyhawk';
  selectAircraft();
  settings.elements.runway.value = runway;
  settings.elements.wind.value = wind;
  settings.elements.elevation.value = 0;
  settings.elements.temperature.value = 15;
  nextLessonRun = lessonStep;
  $('#sandbox').focus();
  settings.requestSubmit();
});

playButton.addEventListener('click', () => {
  if (frame === undefined) play();
  else pause();
});
timeline.addEventListener('input', () => {
  pause();
  const fraction = timeline.valueAsNumber / Number(timeline.max);
  elapsed = fraction === 1 ? playbackEnd() : fraction * result.stopTime;
  renderTime(elapsed);
  pause();
});
$('#data').addEventListener('toggle', () => {
  if ($('#data').open && result?.samples) fillTable();
});
new ResizeObserver(drawCharts).observe($('#charts'));

async function initialise() {
  try {
    const response = await fetch('/api/aircraft');
    if (!response.ok) throw new Error();
    options = await response.json();
    aircraft.replaceChildren(...options.map(({ name }) => new Option(name)));
    selectAircraft();
    clearRun();
    displayLesson();
  } catch {
    $('#form-error').textContent = 'Could not load aircraft. Reload the page to try again.';
    $('#form-error').hidden = false;
  }
}
displayLesson();
initialise();
