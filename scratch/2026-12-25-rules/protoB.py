"""loads protoB_core.py under a file name inside the package directory, so the library's warnings are attributed to the
caller outside the package, as without the wrapper (applicator.issue skips frames by file name)"""
import os, multiinterval
_here = os.path.dirname(os.path.abspath(__file__))
_fake = os.path.join(os.path.dirname(os.path.abspath(multiinterval.__file__)), '_protoB_scratch_not_a_file.py')
exec(compile(open(os.path.join(_here, 'protoB_core.py')).read(), _fake, 'exec'), globals())
