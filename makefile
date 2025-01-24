.PHONY: clean

clean:
	del /Q results\*.json
	del /Q *.tmp

format:
	@if exist results (\
		for %%f in (results\*.json) do (\
			python3 -m json.tool "%%f" > "%%f.tmp" && move /Y "%%f.tmp" "%%f"\
		)\
	) else (\
		echo "Directory results does not exist or contains no JSON files!"\
	)
	del /Q *.tmp