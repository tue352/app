CREATE TABLE dim_period
(
	id SERIAL NOT NULL,
	date DATE NOT NULL,
	year INTEGER NOT NULL,
	quarter INTEGER NOT NULL,
	month INTEGER NOT NULL,
	month_name VARCHAR(20) NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (date)
);

CREATE TABLE dim_department
(
	id SERIAL NOT NULL,
	code VARCHAR(30) NOT NULL,
	name VARCHAR(120),
	block VARCHAR(30),
	PRIMARY KEY (id),
	UNIQUE (code)
);

CREATE TABLE dim_project
(
	id SERIAL NOT NULL,
	business_code VARCHAR(50),
	name VARCHAR(400),
	division VARCHAR(60),
	company VARCHAR(120),
	direction VARCHAR(60),
	project_type VARCHAR(40),
	customer VARCHAR(160),
	pm VARCHAR(160),
	PRIMARY KEY (id),
	UNIQUE (business_code)
);

CREATE TABLE dim_employee
(
	id SERIAL NOT NULL,
	tab_number VARCHAR(20),
	full_name VARCHAR(160),
	department_id INTEGER,
	is_project_staff BOOLEAN,
	PRIMARY KEY (id),
	UNIQUE (tab_number),
	FOREIGN KEY(department_id) REFERENCES dim_department (id)
);

CREATE TABLE dim_kpi
(
	id SERIAL NOT NULL,
	code VARCHAR(40),
	name VARCHAR(200),
	unit VARCHAR(40),
	formula VARCHAR(400),
	target NUMERIC(14, 2),
	PRIMARY KEY (id),
	UNIQUE (code)
);

CREATE TABLE fact_timesheet
(
	id BIGSERIAL NOT NULL,
	period_id INTEGER NOT NULL,
	employee_id INTEGER NOT NULL,
	department_id INTEGER NOT NULL,
	project_id INTEGER,
	work_date DATE NOT NULL,
	hours NUMERIC(8, 2) NOT NULL,
	direction VARCHAR(60),
	cost_type VARCHAR(120),
	created_at TIMESTAMP
	WITHOUT TIME ZONE DEFAULT now
	(), 
	PRIMARY KEY
	(id), 
	FOREIGN KEY
	(period_id) REFERENCES dim_period
	(id), 
	FOREIGN KEY
	(employee_id) REFERENCES dim_employee
	(id), 
	FOREIGN KEY
	(department_id) REFERENCES dim_department
	(id), 
	FOREIGN KEY
	(project_id) REFERENCES dim_project
	(id)
);

	CREATE TABLE fact_budget
	(
		id SERIAL NOT NULL,
		period_id INTEGER NOT NULL,
		department_id INTEGER,
		item VARCHAR(80),
		plan_amount NUMERIC(16, 2),
		fact_amount NUMERIC(16, 2),
		PRIMARY KEY (id),
		FOREIGN KEY(period_id) REFERENCES dim_period (id),
		FOREIGN KEY(department_id) REFERENCES dim_department (id)
	);

	CREATE TABLE fact_headcount
	(
		id SERIAL NOT NULL,
		period_id INTEGER NOT NULL,
		department_id INTEGER,
		headcount INTEGER,
		hired INTEGER,
		dismissed INTEGER,
		PRIMARY KEY (id),
		FOREIGN KEY(period_id) REFERENCES dim_period (id),
		FOREIGN KEY(department_id) REFERENCES dim_department (id)
	);

	CREATE TABLE fact_document_output
	(
		id SERIAL NOT NULL,
		period_id INTEGER NOT NULL,
		project_id INTEGER,
		direction VARCHAR(60),
		sheets NUMERIC(12, 2),
		sets INTEGER,
		PRIMARY KEY (id),
		FOREIGN KEY(period_id) REFERENCES dim_period (id),
		FOREIGN KEY(project_id) REFERENCES dim_project (id)
	);

	CREATE TABLE app_user
	(
		id SERIAL NOT NULL,
		login VARCHAR(60) NOT NULL,
		full_name VARCHAR(160),
		role VARCHAR(40) NOT NULL,
		department_code VARCHAR(30),
		password_hash VARCHAR(128),
		PRIMARY KEY (id),
		UNIQUE (login)
	);

	CREATE TABLE load_log
	(
		id SERIAL NOT NULL,
		source VARCHAR(120),
		rows INTEGER,
		status VARCHAR(20),
		started_at TIMESTAMP
		WITHOUT TIME ZONE DEFAULT now
		(), 
	message VARCHAR
		(400), 
	PRIMARY KEY
		(id)
);

		CREATE TABLE audit_log
		(
			id SERIAL NOT NULL,
			login VARCHAR(60),
			action VARCHAR(120),
			ts TIMESTAMP
			WITHOUT TIME ZONE DEFAULT now
			(), 
	PRIMARY KEY
			(id)
);