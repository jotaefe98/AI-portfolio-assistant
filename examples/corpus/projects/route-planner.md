---
kind: project
title: Route planner (fictional)
---
# Route planner

A fictional side project: a delivery route planner for small courier companies.

## Problem

Couriers planned routes by hand each morning. Routes were long, and drivers often crossed
the city twice.

## Solution

A FastAPI service takes the day's deliveries, calls an open-source routing engine, and
returns an ordered route per driver. Results are cached in PostgreSQL so re-planning after a
late order only recomputes the affected routes.

## Results

In a three-month pilot with a fictional courier, total driving distance fell by 14 percent
and planning time dropped from one hour to five minutes.

## Stack

Python, FastAPI, PostgreSQL with PostGIS, Docker, deployed as a container on a managed
cloud service.
